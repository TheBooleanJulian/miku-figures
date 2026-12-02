#!/usr/bin/env python3
"""
Exchange rates for showing every price in the visitor's chosen currency.
=========================================================================
Reads the European Central Bank's daily euro reference rates (free, no key,
published around 16:00 CET on working days) and writes ../public/rates.json:

    {"date": "2026-12-01", "source": "ECB", "base": "EUR",
     "rates": {"EUR": 1, "SGD": 1.4085, "USD": 1.0907, "JPY": 174.37, ...}}

The app converts with amount / rates[from] * rates[to]. If this fetch fails the
saved file is kept (rates a few days old are fine for browsing), and the app
falls back to built-in approximate rates when rates.json is missing.

Usage:
    python fx_rates.py
"""

import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
RATES_FILE = Path(__file__).parent.parent / "public" / "rates.json"
NEEDED = ("SGD", "USD", "JPY")     # the vendors' price currencies


def parse_ecb(xml_text: str) -> dict:
    root = ET.fromstring(xml_text)
    day = next(c for c in root.iter() if c.tag.endswith("Cube") and c.get("time"))
    rates = {"EUR": 1.0}
    rates.update({c.get("currency"): float(c.get("rate")) for c in day if c.get("currency")})
    missing = [c for c in NEEDED if c not in rates]
    if missing:
        raise ValueError(f"ECB file lacks {missing}")
    return {"date": day.get("time"), "source": "ECB", "base": "EUR", "rates": rates}


def main() -> int:
    try:
        req = urllib.request.Request(ECB_URL, headers={"User-Agent": "miku-figures (daily rates)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = parse_ecb(r.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ET.ParseError, ValueError, StopIteration) as e:
        print(f"FAILED, keeping saved rates: {e}")
        return 1
    old = json.loads(RATES_FILE.read_text(encoding="utf-8")) if RATES_FILE.exists() else None
    if old == data:
        print(f"rates unchanged ({data['date']})")
        return 0
    RATES_FILE.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {RATES_FILE} for {data['date']}: 1 EUR = {data['rates']['SGD']} SGD")
    return 0


if __name__ == "__main__":
    sys.exit(main())
