#!/usr/bin/env python3
"""
Announcements scraper — Hatsune Miku figures that have been announced but are not
yet at the retailers the other scrapers read.
====================================================================================
Plan: docs/plans/2026-12-02-announcements-feed.md

Sources (both read with the standard library, robots.txt checked every run):
  piapro  Crypton's official Hatsune Miku blog, RSS (blog.piapro.net/feed). Posts in
          the "フィギュア" category that are about Miku. The blog.piapro.jp host
          serves a certificate for .net, so the .net host is used.
  bsp     Bandai Spirits prize site, the 初音ミク title page (server-rendered cards
          with name, release text and image). Plush and other goods are skipped.

Writes ../public/news.json: {"updated": ..., "items": [...]}, kept separate from
figures.json because announced items have no price or JAN yet. Only upcoming
items are kept: an entry is dropped once its release month has passed, or when it
has no release month and was announced over 180 days ago. Promo text is not
copied; each entry stores facts, the source's image link and a link to the post.

Usage:
    python news_scraper.py                 # update public/news.json
    python news_scraper.py --dry-run       # fetch and print, write nothing
    python news_scraper.py --pages 12      # read more blog feed pages (backfill)

A failing source keeps its saved entries, so one site being down never empties
the feed.
"""

import argparse
import datetime as dt
import email.utils
import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import ninnin_scraper as N   # robots.txt parsing with wildcards

NEWS_FILE = Path(__file__).parent.parent / "public" / "news.json"
PIAPRO_FEED = "https://blog.piapro.net/feed"
BSP_BASE = "https://bsp-prize.jp"
BSP_MIKU_URL = BSP_BASE + "/title/IP00003994/"
DELAY = 1.5                      # seconds between requests to one site
STALE_DAYS = 180                 # undated announcements are dropped after this

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Accept-Language": "ja,en;q=0.8",
}
CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}encoded"

# Another Crypton character is the subject (their own figures are not archived)
OTHER_CHAR_RE = re.compile(r"鏡音|巡音|KAITO|MEIKO|亞北ネル|弱音ハク|重音テト|GUMI")
MIKU_JP_RE = re.compile(r"ミク|MIKU", re.I)
# Prize-site goods that are not figures
GOODS_JP_RE = re.compile(
    r"ぬいぐるみ|ちびぐるみ|マスコット|クッション|ブランケット|タオル|キーホルダー|キーチェーン|"
    r"アクリル|ラバー|バッグ|ポーチ|缶バッジ|マグ|タンブラー|ポスター|ストラップ")
YM_RE = re.compile(r"(\d{4})年\s*0?(\d{1,2})月")
# "発売時期：2027年6月", "2027年11月頃発売", "お届け：2027年2月予定"
RELEASE_LABELLED_RE = re.compile(
    r"(?:発売|発送|お届け|登場|出荷)[^。\n]{0,8}?[:：]?\s*(\d{4}年\s*\d{1,2}月[^\s、。）)]{0,10})")
RELEASE_TRAILING_RE = re.compile(r"(\d{4}年\s*\d{1,2}月[上中下旬頃]*)\s*(?:発売|発送|お届け|より順次|登場|予定)")
BSP_CARD_RE = re.compile(
    r'<a href="(/item/\d+/)">\s*<figure class="products_img"><img src="([^"]+)"[^>]*></figure>\s*'
    r'<p class="products_name">(.*?)</p>\s*<p class="products_date">(.*?)</p>', re.S)
MAKER_RE = re.compile(r"^[「【]?([^「」【】！!、]{2,30}?)(?:より|から)")


class SourceError(Exception):
    """A source could not be read (network, robots.txt, unexpected markup)."""


# ──────────────────────────────────────────────
# HTTP
# ──────────────────────────────────────────────

_robots: dict[str, list] = {}


def fetch(url: str) -> str:
    host = url.split("/", 3)[2]
    if host not in _robots:
        _robots[host] = _get_robots(f"https://{host}/robots.txt")
    if not N.robots_allows(url, _robots[host]):
        raise SourceError(f"robots.txt disallows {url}")
    time.sleep(DELAY)
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as e:
        raise SourceError(f"{url}: {e}") from e


def _get_robots(url: str) -> list:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
            return N.robots_rules(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return []                        # no robots.txt: nothing disallowed
        raise SourceError(f"{url}: HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise SourceError(f"{url}: {e}") from e


# ──────────────────────────────────────────────
# PARSING (pure functions, covered by test_scrapers.py)
# ──────────────────────────────────────────────

def release_month(text: str | None) -> str | None:
    m = YM_RE.search(text or "")
    return f"{m[1]}-{int(m[2]):02d}" if m else None


def find_release(text: str) -> str | None:
    m = RELEASE_LABELLED_RE.search(text) or RELEASE_TRAILING_RE.search(text)
    return re.sub(r"\s+", "", m[1]) if m else None


def is_miku_post(title: str, body: str) -> bool:
    if MIKU_JP_RE.search(title):
        return True
    if OTHER_CHAR_RE.search(title):
        return False
    return "初音ミク" in body


def parse_piapro_feed(xml_text: str) -> list[dict]:
    """Miku figure posts of one feed page."""
    items = []
    for it in ET.fromstring(xml_text).findall("./channel/item"):
        if "フィギュア" not in [c.text for c in it.findall("category")]:
            continue
        title = html.unescape(it.findtext("title") or "").strip()
        body_html = it.findtext(CONTENT_NS) or it.findtext("description") or ""
        body = html.unescape(re.sub(r"<[^>]+>", " ", body_html))
        if not is_miku_post(title, body):
            continue
        link = (it.findtext("link") or "").strip()
        guid = it.findtext("guid") or link
        post_id = (re.search(r"[?&]p=(\d+)", guid) or re.search(r"/([^/]+)/?$", link))
        images = [u for u in re.findall(r'<img[^>]+src="([^"]+)"', body_html) if "s.w.org" not in u]
        pub = email.utils.parsedate_to_datetime(it.findtext("pubDate")).date().isoformat()
        rel = find_release(body)
        maker = MAKER_RE.match(title)
        items.append({
            "id": f"piapro:{post_id[1] if post_id else link}",
            "source": "piapro",
            "title": title,
            "url": link,
            "announced": pub,
            "maker": maker[1].strip() if maker else None,
            "release_text": rel,
            "release_month": release_month(rel),
            "image_url": images[0] if images else None,
            "kind": "figure",
            "matched_figure_id": None,
        })
    return items


def parse_bsp_cards(page: str, today: dt.date) -> list[dict]:
    """Miku prize figures on a bsp-prize.jp listing page."""
    items = []
    for path, img, name, date in BSP_CARD_RE.findall(page):
        name = html.unescape(re.sub(r"\s+", " ", name)).strip()
        if not MIKU_JP_RE.search(name) or OTHER_CHAR_RE.search(name) or GOODS_JP_RE.search(name):
            continue
        rel = html.unescape(re.sub(r"<br\s*/?>|\s+", "", date))
        items.append({
            "id": f"bsp:{path.strip('/').split('/')[-1]}",
            "source": "bsp",
            "title": name,
            "url": BSP_BASE + path,
            "announced": today.isoformat(),   # first seen; kept on later runs
            "maker": "Bandai Spirits",
            "release_text": rel,
            "release_month": release_month(rel),
            "image_url": BSP_BASE + img.replace("250w_250h", "500w_500h"),
            "kind": "prize",
            "matched_figure_id": None,
        })
    return items


def merge(saved: list[dict], fresh: list[dict], today: dt.date) -> list[dict]:
    """Add new entries, refresh known ones (keeping when they were first announced),
    then drop released and stale ones. Newest announcement first."""
    by_id = {e["id"]: e for e in saved}
    for e in fresh:
        old = by_id.get(e["id"])
        if old:
            e = {**e, "announced": min(old["announced"], e["announced"]),
                 "matched_figure_id": old.get("matched_figure_id")}
        by_id[e["id"]] = e
    this_month = today.strftime("%Y-%m")
    cutoff = (today - dt.timedelta(days=STALE_DAYS)).isoformat()
    keep = [e for e in by_id.values()
            if (e["release_month"] or "") >= this_month
            or (not e["release_month"] and e["announced"] >= cutoff)]
    return sorted(keep, key=lambda e: (e["announced"], e["id"]), reverse=True)


# ──────────────────────────────────────────────
# SOURCES
# ──────────────────────────────────────────────

def scrape_piapro(pages: int) -> list[dict]:
    out = []
    for p in range(1, pages + 1):
        url = PIAPRO_FEED if p == 1 else f"{PIAPRO_FEED}?paged={p}"
        try:
            out += parse_piapro_feed(fetch(url))
        except SourceError:
            if p == 1:
                raise
            break                            # ran past the last page
        except ET.ParseError as e:
            raise SourceError(f"{url}: not RSS ({e})") from e
    return out


def scrape_bsp(today: dt.date) -> list[dict]:
    page = fetch(BSP_MIKU_URL)
    if "products_item" not in page:
        raise SourceError(f"{BSP_MIKU_URL}: no product cards (markup changed?)")
    return parse_bsp_cards(page, today)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--dry-run", action="store_true", help="fetch and print, write nothing")
    ap.add_argument("--pages", type=int, default=2, help="blog feed pages to read (10 posts each)")
    args = ap.parse_args()

    today = dt.date.today()
    saved = []
    if NEWS_FILE.exists():
        saved = json.loads(NEWS_FILE.read_text(encoding="utf-8")).get("items", [])

    fresh, failed = [], []
    for name, run in (("piapro", lambda: scrape_piapro(args.pages)), ("bsp", lambda: scrape_bsp(today))):
        try:
            got = run()
            print(f"[{name}] {len(got)} Miku figure announcements")
            fresh += got
        except SourceError as e:
            print(f"[{name}] FAILED, keeping saved entries: {e}")
            failed.append(name)
            fresh += [x for x in saved if x["source"] == name]

    items = merge(saved, fresh, today)
    upcoming = sum(1 for e in items if e["release_month"])
    print(f"{len(items)} entries kept ({upcoming} with a release month)")
    if args.dry_run:
        for e in items:
            print(f"  {e['announced']}  {e['release_month'] or '?':7}  {e['source']:6}  {e['title'][:70]}")
        return 1 if len(failed) == 2 else 0

    if items != saved or not NEWS_FILE.exists():
        NEWS_FILE.write_text(json.dumps(
            {"updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "items": items},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {NEWS_FILE}")
    else:
        print("no change")
    return 1 if len(failed) == 2 else 0


if __name__ == "__main__":
    sys.exit(main())
