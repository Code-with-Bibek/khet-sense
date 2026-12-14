#!/usr/bin/env python3
"""Append Kalimati prices to a growing history CSV, one row per crop per day.

This is how KhetSense earns a real backtest: run it once a day and the
history builds itself from the same published list the app already uses.
No prices are invented. Rows already present for a date and crop are
never duplicated or overwritten, so running it twice is harmless.

Usage:
  python3 collect_history.py           # record the cached snapshot (offline safe)
  python3 collect_history.py --fetch   # fetch today's list first, then record it

The first run also seeds yesterday's partial list (minimum prices only,
from data/kalimati_2026-12-11_partial.json) with blank avg/max, so the
history starts with the two real days the app already ships with.

Suggested daily habit (manual, no scheduler is installed by this script):
run the --fetch form each morning after the market list is published.
After 30 days the signal can be judged on a month of real prices.
After a season it can be backtested honestly. See VALIDATION.md.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SNAPSHOT = ROOT / "data" / "kalimati_snapshot.json"
PARTIAL = ROOT / "data" / "kalimati_2026-12-11_partial.json"
HISTORY = ROOT / "data" / "price_history.csv"
FIELDS = ["date", "name", "unit", "min", "avg", "max", "source"]


def snapshot_rows(snap):
    return [{"date": snap["date"], "name": i["name"], "unit": i["unit"],
             "min": i["min"], "avg": i["avg"], "max": i["max"],
             "source": snap["source"]} for i in snap["items"]]


def partial_rows(partial):
    return [{"date": partial["date"], "name": name, "unit": "KG",
             "min": value, "avg": "", "max": "",
             "source": partial["source"]}
            for name, value in sorted(partial["items_min_only"].items())]


def append_rows(rows, history=HISTORY):
    """Append rows whose (date, name) is not already recorded.
    Returns (added, skipped)."""
    existing = set()
    if history.exists():
        with history.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                existing.add((row["date"], row["name"]))
    new = [r for r in rows if (r["date"], r["name"]) not in existing]
    history.parent.mkdir(parents=True, exist_ok=True)
    write_header = not history.exists()
    with history.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerows(new)
    return len(new), len(rows) - len(new)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--fetch" in argv:
        import fetch_prices
        if fetch_prices.main() != 0:
            print("fetch failed, recording the cached snapshot instead",
                  file=sys.stderr)
    snap = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    rows = snapshot_rows(snap)
    if PARTIAL.exists():
        rows = partial_rows(json.loads(PARTIAL.read_text(encoding="utf-8"))) + rows
    added, skipped = append_rows(rows)
    print("price_history.csv: %d rows added, %d already present (snapshot %s, %d items)"
          % (added, skipped, snap["date"], len(snap["items"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
