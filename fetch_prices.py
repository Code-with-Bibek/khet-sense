#!/usr/bin/env python3
"""Fetch today's Kalimati wholesale price list and cache it, date-stamped.

Source: Artha Kendra republication of the Kalimati Fruits and Vegetables
Market Development Board daily list. There is no open API, so this parses
the public page's data attributes. If the fetch fails, the app falls back
to the last cached snapshot and labels its date. Prices are never invented.
"""
import json, re, sys, urllib.request
from datetime import date
from pathlib import Path

URL = "https://www.arthakendra.com/vegetable-price-kalimati-nepal"
OUT = Path(__file__).parent / "data" / "kalimati_snapshot.json"
ROW = re.compile(
    r'<option value="([^"]+)"\s+data-unit="([^"]+)"\s+data-min="([\d.]+)"\s+'
    r'data-avg="([\d.]+)"\s+data-max="([\d.]+)"')

def fetch(url=URL):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 KhetSense/0.1"})
    html = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "ignore")
    items, seen = [], set()
    for name, unit, mn, avg, mx in ROW.findall(html):
        if name in seen:
            continue
        seen.add(name)
        items.append({"name": name, "unit": unit.upper(),
                      "min": float(mn), "avg": float(avg), "max": float(mx)})
    if len(items) < 50:
        raise RuntimeError(f"only {len(items)} rows parsed, refusing to cache")
    return items

def main():
    try:
        items = fetch()
    except Exception as e:
        print(f"fetch failed ({e}); keeping cached snapshot at {OUT}", file=sys.stderr)
        return 1
    snap = {"date": date.today().isoformat(), "source": URL,
            "source_name": "Kalimati daily wholesale list via Artha Kendra",
            "items": items}
    OUT.write_text(json.dumps(snap, ensure_ascii=False, indent=1))
    print(f"cached {len(items)} items for {snap['date']} -> {OUT}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
