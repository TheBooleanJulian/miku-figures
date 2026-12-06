#!/usr/bin/env python3
"""
ToyCoin scraper — Singapore shop, prices in SGD.
================================================
ToyCoin (toycoin.com.sg) is a Shopify store whose robots.txt allows product and
collection pages. Its Vocaloid collection's bulk listing (products.json, 250 per
page) carries everything needed (title, maker, type, SKU = JAN barcode, SGD price,
stock, pre-order tag, description, image), so a run is one or two requests and no
product pages. Shopify's bot protection blocked this IP after a few dozen bulk
requests across the whole catalogue, so keep it that way: the collection only,
slow, and a run that meets a block ends without touching saved data.

Each run sees the whole collection, so it:
  * keeps a row (source="toycoin") for figures no other source has, refreshing its
    price and stock;
  * records ToyCoin's price for figures another source already has in
    public/offers.json (see offers.py), which the site shows as a price comparison.

Usage:
    python toycoin_scraper.py
"""

import json
import re
import sys
import time
import urllib.error
import urllib.request

import hlj_scraper as h
import latendo_scraper as L
import offers as O
from hlj_scraper import log
from solaris_scraper import NON_FIGURE_RE

BASE = "https://toycoin.com.sg"
# Add a collection here if Miku figures turn up outside it.
COLLECTIONS = ["vocaloid"]
LIST_URL = BASE + "/collections/{collection}/products.json?limit=250&page={page}"
MAX_PAGES = 6                    # ~350 products in the collection: 2 pages
DELAY = 5.0                      # seconds between requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; miku-figures-archive; "
                  "+https://github.com/TheBooleanJulian/miku-figures)",
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
}

USED_RE = re.compile(r"pre-?owned|second.?hand|\bused\b", re.I)
JAN_RE = re.compile(r"\d{8,14}")


class Blocked(Exception):
    pass


def fetch_json(url: str, retry: bool = True) -> dict:
    """GET a JSON listing. Any error, or an HTML challenge page, raises Blocked;
    a rate limit (429) is waited out once."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
            body = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 429 and retry:
            try:
                wait = min(int(e.headers.get("Retry-After") or 60), 120)
            except ValueError:
                wait = 60
            log.warning(f"429 from ToyCoin; waiting {wait}s and trying once more")
            time.sleep(wait)
            return fetch_json(url, retry=False)
        raise Blocked(f"HTTP {e.code} for {url}")
    except Exception as e:
        raise Blocked(f"{type(e).__name__} for {url}: {e}")
    try:
        return json.loads(body)
    except ValueError:
        raise Blocked(f"not JSON (bot challenge?) for {url}")


def collect_products() -> list[dict]:
    seen: dict[int, dict] = {}
    for collection in COLLECTIONS:
        for page in range(1, MAX_PAGES + 1):
            if seen or page > 1:
                time.sleep(DELAY)
            products = fetch_json(LIST_URL.format(collection=collection, page=page)).get("products", [])
            for p in products:
                seen.setdefault(p["id"], p)
            log.info(f"[{collection}] page {page}: {len(products)} products")
            if len(products) < 250:
                break
    return list(seen.values())


def status_of(p: dict) -> str | None:
    variants = p.get("variants") or []
    if not variants or all("available" not in v for v in variants):
        return None
    if not any(v.get("available") for v in variants):
        return "sold_out"
    tags = p.get("tags") or []
    tags = tags.split(",") if isinstance(tags, str) else tags
    return "preorder" if any("preorder" in t.lower().replace("-", "") for t in tags) else "in_stock"


def to_row(p: dict) -> dict | None:
    """A figure row from one products.json entry, or None for goods / second-hand."""
    title = (p.get("title") or "").strip()
    vendor = (p.get("vendor") or "").strip() or None
    ptype = p.get("product_type") or ""
    if USED_RE.search(title) or NON_FIGURE_RE.search(ptype):
        return None
    name = re.sub(rf"\s+by\s+{re.escape(vendor)}\s*$", "", title, flags=re.I) if vendor else title
    typ = h.classify(name, vendor)
    if typ is None:
        return None

    variants = p.get("variants") or []
    v = next((x for x in variants if x.get("available")), variants[0] if variants else {})
    try:
        price = float(v.get("price"))
    except (TypeError, ValueError):
        price = None
    code = next((c.strip() for c in (v.get("barcode"), v.get("sku")) if c and JAN_RE.fullmatch(c.strip())), None)
    scale_m = h.SCALE_RE.search(name)
    events = h.extract_events(name)
    body, size = h.clean_description(p.get("body_html"))
    images = p.get("images") or []
    return {
        "id": f"TC{p['id']}",
        "name": name,
        "manufacturer": vendor,
        "release_date": None,
        "year": None,
        "type": typ,
        "scale": f"1/{scale_m.group(1)}" if scale_m else None,
        "price_jpy": None,
        "price_sgd": price,
        "price_usd": None,
        "image_url": images[0].get("src") if images else None,
        "detail_url": f"{BASE}/products/{p['handle']}",
        "events": events,
        "illustrator": h.extract_illustrator(name),
        "tags": [t for t in [typ, *events, vendor] if t],
        "description": body[:600],
        "dimensions": size,
        "material": None,
        "barcode": code,
        "mfc_owned_count": None,
        "series": None,
        "category": None,
        "item_type": ptype or None,
        "status": status_of(p),
        "source": "toycoin",
        "handle": p["handle"],
    }


class Others:
    """Other sources' rows, to find the figure a ToyCoin listing duplicates."""

    def __init__(self, rows: list[dict]):
        self.by_code = {f["barcode"]: f for f in rows if f.get("barcode")}
        self.keyed = [(L.match_key(f), f) for f in rows]

    def match(self, row: dict) -> dict | None:
        """Barcodes decide when both sides have one; otherwise fall back to names."""
        if row.get("barcode") and row["barcode"] in self.by_code:
            return self.by_code[row["barcode"]]
        key = L.match_key(row)
        return next((f for k, f in self.keyed
                     if not (row.get("barcode") and f.get("barcode")) and L.same_figure(key, k)), None)


def merge(saved: list[dict], products: list[dict]) -> tuple[list[dict], dict[str, dict], int]:
    """(all rows, ToyCoin offers keyed for offers.json, new rows) after one full listing."""
    others_rows = [f for f in saved if f.get("source") != "toycoin"]
    others = Others(others_rows)
    mine = {f["handle"]: f for f in saved if f.get("source") == "toycoin" and f.get("handle")}
    offers: dict[str, dict] = {}
    new = 0
    for p in products:
        row = to_row(p)
        if row is None:
            continue
        dup = others.match(row)
        if dup is not None:
            mine.pop(row["handle"], None)          # another source has it now
            o = O.offer("toycoin", row["price_sgd"], "SGD", row["detail_url"], row["status"])
            if o:
                offers[O.key_for(dup)] = o
            continue
        new += row["handle"] not in mine
        mine[row["handle"]] = row
    # Rows ToyCoin no longer lists stay in the archive, unless another source has them
    listed = {p.get("handle") for p in products}
    for handle, f in list(mine.items()):
        if handle not in listed and others.match(f):
            del mine[handle]
    return others_rows + list(mine.values()), offers, new


def main() -> int:
    saved = json.loads(h.FIGURES_FILE.read_text(encoding="utf-8")) if h.FIGURES_FILE.exists() else []
    try:
        products = collect_products()
    except Blocked as e:
        log.warning(f"ToyCoin unavailable; keeping saved rows and offers ({e}).")
        return 0
    rows, offers, new = merge(saved, products)
    O.save(O.replace_source(O.load(), "toycoin", offers))
    mine = sum(f.get("source") == "toycoin" for f in rows)
    log.info(f"Done. {len(products)} listed | ToyCoin rows: {mine} (new {new}) | "
             f"price offers on other sources' figures: {len(offers)}")
    h.write_outputs(rows, new, "toycoin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
