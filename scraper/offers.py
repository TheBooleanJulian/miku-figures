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
from datetime import date, timedelta
from pathlib import Path

import hlj_scraper as h
import latendo_scraper as L

OFFERS_FILE = h.OUTPUT_DIR / "offers.json"
RECHECK_DAYS = 14        # a skipped product is fetched again after this many days (price refresh)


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


def remove(data: dict, key: str, source: str) -> None:
    rows = [x for x in data.get(key, []) if x["source"] != source]
    if rows:
        data[key] = rows
    else:
        data.pop(key, None)


class Index:
    """Other sources' rows, to find the figure a listing duplicates."""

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


# ──────────────────────────────────────────────
# Re-checking skipped products (Solaris, Nin-Nin-Game)
# ──────────────────────────────────────────────
# Products skipped as goods or duplicates are never fetched again by the normal run,
# so their prices for figures other sources have were never kept. A per-source check
# file records each fetch: {id: [date, result, offer key or None]}, result being
# "offer" (another source's figure; price kept), "goods", "new" (neither: left alone),
# "used" (second-hand) or "error". Unchecked ids come first; "offer" and "error" ones are
# fetched again after RECHECK_DAYS so prices stay current; the others are final.

def load_checks(path: Path) -> dict[str, list]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_checks(path: Path, checks: dict[str, list]) -> None:
    path.write_text(json.dumps(dict(sorted(checks.items())), separators=(",", ":")).replace("],", "],\n"),
                    encoding="utf-8")


def due(checks: dict[str, list], ids: list[str], today: date | None = None) -> list[str]:
    """`ids` to fetch, in order: never checked, then stale offers/errors (oldest first)."""
    today = today or date.today()
    cutoff = (today - timedelta(days=RECHECK_DAYS)).isoformat()
    fresh = [i for i in ids if i not in checks]
    stale = sorted((i for i in ids if i in checks and checks[i][1] in ("offer", "error") and checks[i][0] <= cutoff),
                   key=lambda i: checks[i][0])
    return fresh + stale


def record_check(checks: dict, data: dict, source: str, pid: str, result: str,
                 match: dict | None = None, o: dict | None = None) -> None:
    """Store one fetch's outcome; an offer it no longer produces is removed."""
    old_key = (checks.get(pid) or [None, None, None])[2]
    key = key_for(match) if match is not None and o is not None else None
    if old_key and old_key != key:
        remove(data, old_key, source)
    if key:
        add(data, key, o)
    checks[pid] = [date.today().isoformat(), "offer" if key else result, key]
