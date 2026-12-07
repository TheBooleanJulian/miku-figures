#!/usr/bin/env python3
"""
Solaris Japan scraper — adds Hatsune Miku figures that HLJ doesn't carry.
==========================================================================
Solaris is a Shopify store whose agents.md allows read-only browsing of search
and product pages/JSON. It rate-limits per IP (HTTP 429), so this scraper is
slow on purpose, honours Retry-After, and ends the run early instead of
hammering. Standard library only; reuses the HLJ scraper's classifier/storage.

Usage:
    python solaris_scraper.py             # fetch up to MAX_NEW new products
    python solaris_scraper.py --limit 2   # first 2 search pages (dev/test)

Rows are written to ../public/figures.json with source="solaris". Products whose
JAN barcode already exists in another source's rows are skipped (HLJ wins).
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import hlj_scraper as h
import offers as O
from hlj_scraper import log

BASE = "https://solarisjapan.com"
SEARCH_URL = BASE + "/search?q={query}&type=product&page={page}"
# "hatsune miku" is capped at 1000 results, which cuts off many Project SEKAI
# listings; their own query reaches them.
SEARCH_QUERIES = ["hatsune+miku", "project+sekai"]
PRODUCT_JSON = BASE + "/products/{handle}.json"
MAX_PAGES = 45                   # search is capped at 1000 results (~42 pages)
MAX_NEW = 300                    # products fetched per run; the backlog clears over a few daily runs
DELAY = 3.5                      # seconds between requests
MAX_429 = 3                      # consecutive rate-limit hits before ending the run
SKIP_FILE = Path(__file__).parent / "solaris_skip.json"   # handles known to be goods/duplicates
CHECKS_FILE = Path(__file__).parent / "solaris_offer_checks.json"  # re-check log of skipped handles (offers.py)
OFFER_CHECKS = 150               # skipped products re-fetched per run for their price (backfill, then refresh)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; miku-figures-archive; "
                  "+https://github.com/TheBooleanJulian/miku-figures)",
    "Accept-Language": "en-US,en;q=0.9",
}

HANDLE_RE = re.compile(r'href="/products/([^"?/]+)\?_pos=')
# Product types that are plainly not figures
NON_FIGURE_RE = re.compile(
    r"card|apparel|clothing|accessor|\bbag|game|console|book|\bcd\b|dvd|blu-?ray|music|"
    r"stationery|poster|jewel|watch", re.I)


class RateLimited(Exception):
    pass


_429s = 0


def fetch(url: str) -> str | None:
    """GET with 429 handling. None on any non-rate-limit failure."""
    global _429s
    while True:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
                _429s = 0
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                _429s += 1
                wait = min(int(e.headers.get("Retry-After") or 60), 300)
                log.warning(f"429 from Solaris ({_429s}/{MAX_429}); waiting {wait}s")
                if _429s >= MAX_429:
                    raise RateLimited(url)
                time.sleep(wait)
                continue
            log.warning(f"HTTP {e.code} for {url}")
            return None
        except Exception as e:
            log.warning(f"{type(e).__name__} for {url}: {e}")
            return None


def collect_handles(page_limit: int) -> list[str]:
    handles: list[str] = []
    for query in SEARCH_QUERIES:
        for page in range(1, page_limit + 1):
            body = fetch(SEARCH_URL.format(query=query, page=page))
            if body is None:
                break
            on_page = list(dict.fromkeys(HANDLE_RE.findall(body)))
            found = [x for x in on_page if x not in handles]
            log.info(f"[{query}] search page {page}: {len(found)} new handles")
            time.sleep(DELAY)
            if not on_page:                 # past the last page
                break
            handles += found
    return handles


def to_row(p: dict) -> dict | None:
    title = p.get("title", "")
    vendor = p.get("vendor") or None
    ptype = p.get("product_type") or ""
    if NON_FIGURE_RE.search(ptype):
        return None
    # "Franchise - Character - [Scale -] Name (Maker)"  ->  "Character [Scale] Name"
    parts = [x.strip() for x in title.split(" - ")]
    name = " ".join(parts[1:] if len(parts) >= 3 else parts)
    if vendor:
        name = re.sub(rf"\s*\({re.escape(vendor)}\)\s*$", "", name)
    typ = h.classify(name, vendor)
    if typ is None:
        return None
    if "plush" in ptype.lower() and typ == "Other":
        typ = "Plush / Soft"

    variants = p.get("variants") or []
    new = next((v for v in variants if (v.get("option1") or "").lower() == "brand new"),
               variants[0] if variants else {})
    try:
        price = float(new.get("price"))
    except (TypeError, ValueError):
        price = None
    cur = new.get("price_currency") or "USD"
    scale_m = h.SCALE_RE.search(name)
    events = h.extract_events(name)
    body, size = h.clean_description(p.get("body_html"))
    return {
        "id": f"SJ{p['id']}",
        "name": name,
        "manufacturer": vendor,
        "release_date": None,
        "year": None,
        "type": typ,
        "scale": f"1/{scale_m.group(1)}" if scale_m else None,
        "price_jpy": None,
        "price_sgd": price if cur == "SGD" else None,
        "price_usd": price if cur == "USD" else None,
        "image_url": (p.get("image") or {}).get("src"),
        "detail_url": f"{BASE}/products/{p['handle']}",
        "events": events,
        "illustrator": h.extract_illustrator(name),
        "tags": [t for t in [typ, *events, vendor] if t],
        "description": body[:600],
        "dimensions": size,
        "material": None,
        "barcode": (new.get("barcode") or "").strip() or None,
        "mfc_owned_count": None,
        "series": None,
        "category": None,
        "item_type": ptype or None,
        "source": "solaris",
        "handle": p["handle"],
    }


def worth_checking(handle: str) -> bool:
    """A skipped handle that could be a Miku figure. Most skipped handles are other
    products Solaris's search also returns (Akira, Touhou, ...): not worth a fetch."""
    words = handle.replace("-", " ")
    return bool(h.MIKU_RE.search(words)) and not h.MERCH_RE.search(words)


def offer_of(row: dict) -> dict | None:
    cur = "SGD" if row["price_sgd"] else "USD"
    return O.offer("solaris", row["price_sgd"] or row["price_usd"], cur, row["detail_url"])


def main(page_limit: int, max_checks: int = OFFER_CHECKS) -> int:
    saved = json.loads(h.FIGURES_FILE.read_text(encoding="utf-8")) if h.FIGURES_FILE.exists() else []
    mine = {f["handle"]: f for f in saved if f.get("source") == "solaris" and f.get("handle")}
    for f in mine.values():                       # re-clean rows saved by an older version
        f["description"], size = h.clean_description(f.get("description"))
        f["dimensions"] = f.get("dimensions") or size
    others = [f for f in saved if f.get("source") != "solaris"]
    other_codes = {f["barcode"] for f in others if f.get("barcode")}
    skip = set(json.loads(SKIP_FILE.read_text())) if SKIP_FILE.exists() else set()
    log.info(f"Loaded {len(mine)} Solaris rows, {len(others)} from other sources, {len(skip)} skipped handles.")

    offers = O.load()
    checks = O.load_checks(CHECKS_FILE)
    index = O.Index(others)
    new = skipped = checked = 0
    try:
        handles = collect_handles(page_limit)
        todo = [x for x in handles if x not in mine and x not in skip]
        log.info(f"{len(handles)} handles; {len(todo)} to fetch (cap {MAX_NEW}).")
        for i, handle in enumerate(todo[:MAX_NEW], 1):
            body = fetch(PRODUCT_JSON.format(handle=handle))
            time.sleep(DELAY)
            if body is None:
                continue
            try:
                row = to_row(json.loads(body)["product"])
            except (ValueError, KeyError):
                continue
            if row is None or (row["barcode"] and row["barcode"] in other_codes):
                if row is None:
                    O.record_check(checks, offers, "solaris", handle, "goods")
                else:                            # another source's figure: keep Solaris's price
                    match = index.match(row)
                    O.record_check(checks, offers, "solaris", handle, "new", match, offer_of(row) if match else None)
                skip.add(handle)                 # goods, or already carried by another source
                skipped += 1
                continue
            mine[handle] = row
            new += 1
            if i % 25 == 0:
                log.info(f"[{i}/{min(len(todo), MAX_NEW)}] {row['name'][:60]}")

        # Skipped products: fetch again for their price on other sources' figures
        due = O.due(checks, sorted(x for x in skip if worth_checking(x)))
        log.info(f"Re-checking {min(len(due), max_checks)} of {len(due)} skipped products due for a price check.")
        for handle in due[:max_checks]:
            body = fetch(PRODUCT_JSON.format(handle=handle))
            time.sleep(DELAY)
            try:
                row = to_row(json.loads(body)["product"]) if body else None
            except (ValueError, KeyError):
                body = None
            if body is None:
                O.record_check(checks, offers, "solaris", handle, "error")
            elif row is None:
                O.record_check(checks, offers, "solaris", handle, "goods")
            else:
                match = index.match(row)
                O.record_check(checks, offers, "solaris", handle, "new", match, offer_of(row) if match else None)
            checked += 1
    except RateLimited as e:
        log.warning(f"Rate limited; ending the run early and keeping progress ({e}).")

    SKIP_FILE.write_text(json.dumps(sorted(skip)))
    O.save_checks(CHECKS_FILE, checks)
    O.save(offers)
    log.info(f"Done. New: {new} | Skipped (goods/duplicates): {skipped} | Price checks: {checked} | "
             f"Solaris offers: {sum(o['source'] == 'solaris' for v in offers.values() for o in v)}")
    h.write_outputs(others + list(mine.values()), new, "solaris")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Solaris Japan -> Hatsune Miku Figure Scraper")
    ap.add_argument("--limit", type=int, default=MAX_PAGES, help="Max search pages per query (testing)")
    ap.add_argument("--offer-checks", type=int, default=OFFER_CHECKS, help="Skipped products to re-check for prices")
    args = ap.parse_args()
    sys.exit(main(args.limit, args.offer_checks))
