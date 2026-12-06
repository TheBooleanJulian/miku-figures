"""
Other shops' prices for figures the archive already has (price comparison).
===========================================================================
figures.json keeps one row per figure, owned by the first source that listed it.
When another shop sells the same figure, its price goes here instead:

    public/offers.json = {
        "<JAN barcode>" or "id:<figure id>": [
            {"source": "toycoin", "price": 92.0, "currency": "SGD",
             "url": "https://...", "status": "preorder", "checked": "2026-12-07"},
            ...
        ],
    }

Rows with a barcode are keyed by it, so an offer survives another source taking the
row over; rows without one are keyed by figure id. The frontend shows a figure's own
price plus these, ignoring offers from the row's own source. `status` is "in_stock",
"preorder", "sold_out" or None (unknown). Standard library only.
"""

import json
from datetime import date

import hlj_scraper as h

OFFERS_FILE = h.OUTPUT_DIR / "offers.json"


def key_for(fig: dict) -> str:
    return fig["barcode"] if fig.get("barcode") else f"id:{fig['id']}"


def offer(source: str, price: float | None, currency: str, url: str, status: str | None = None) -> dict | None:
    if not price or price <= 0:
        return None
    return {"source": source, "price": price, "currency": currency, "url": url,
            "status": status, "checked": date.today().isoformat()}


def load() -> dict[str, list[dict]]:
    try:
        return json.loads(OFFERS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(data: dict[str, list[dict]]) -> None:
    data = {k: sorted(v, key=lambda o: o["source"]) for k, v in sorted(data.items()) if v}
    OFFERS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def replace_source(data: dict, source: str, new: dict[str, dict]) -> dict:
    """All of `source`'s offers become `new` (key -> offer): for a scraper that sees its
    whole catalogue each run, so offers it no longer lists disappear."""
    out = {k: [o for o in v if o["source"] != source] for k, v in data.items()}
    for k, o in new.items():
        out.setdefault(k, []).append(o)
    return {k: v for k, v in out.items() if v}


def add(data: dict, key: str, o: dict | None) -> None:
    """Add or update one offer (for scrapers that only meet a duplicate once)."""
    if o is None:
        return
    rows = [x for x in data.get(key, []) if x["source"] != o["source"]]
    data[key] = rows + [o]
