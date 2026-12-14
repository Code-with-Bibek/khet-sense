#!/usr/bin/env python3
"""KhetSense signal stress test.

IMPORTANT, READ FIRST: the price series in this file are SYNTHETIC.
They are generated here with a fixed seed to check that the sell/wait
logic behaves sensibly in known market shapes (rising, falling, flat,
volatile, seasonal, mean reverting, pure noise). A synthetic test can
catch logic bugs. It cannot prove the advice earns a real farmer more
money, because a trending synthetic series flatters a trend following
signal by construction. The real test needs the historical Kalimati
series (Open Data Nepal, June 2013 to September 2023) or the daily
history that collect_history.py is now accumulating. See VALIDATION.md.

Protocol, identical for every scenario:
  A farmer has a crop ready on day t. The signal sees the last
  LOOKBACK days up to and including day t, nothing from the future.
  SELL or HOLD means sell on day t. WAIT means hold one day and ask
  again, for at most MAX_WAIT days, and never past the crop shelf life.
  While waiting, STORAGE_LOSS_PER_DAY of the quantity is lost, so the
  realised price is the sale price times what is left.
  Baseline is the naive choice: sell on day t.
Every start day after the lookback is one decision, so decisions
overlap. That is fine for a logic stress test and is stated here so
nobody mistakes the count for independent farmer seasons.
"""
import math
import random
import statistics

from khetsense import signal, shelf_life

LOOKBACK = 7
MAX_WAIT = 7
STORAGE_LOSS_PER_DAY = 0.005  # 0.5% of quantity per day held, stated assumption
DAYS = 730
SEED = 20261212


def series_rising(rng):
    price, out = 40.0, []
    for _ in range(DAYS):
        price *= 1 + 0.012 + rng.gauss(0, 0.008)
        out.append(price)
    return out


def series_falling(rng):
    price, out = 90.0, []
    for _ in range(DAYS):
        price *= 1 - 0.012 + rng.gauss(0, 0.008)
        out.append(price)  # level decays toward zero; only % moves matter here
    return out


def series_flat(rng):
    return [50 + rng.gauss(0, 0.7) for _ in range(DAYS)]


def series_volatile(rng):
    price, out = 50.0, []
    for _ in range(DAYS):
        price *= 1 + rng.gauss(0, 0.09)
        price = min(max(price, 12.0), 160.0)
        out.append(price)
    return out


def series_seasonal(rng):
    out = []
    for d in range(DAYS):
        out.append(50 + 18 * math.sin(2 * math.pi * d / 90) + rng.gauss(0, 1.5))
    return out


def series_mean_reverting(rng):
    price, out = 50.0, []
    for _ in range(DAYS):
        price += 0.12 * (50 - price) + rng.gauss(0, 2.2)
        out.append(max(price, 5.0))
    return out


def series_noise(rng):
    """Random walk with no drift. No honest signal should beat selling
    today here once storage loss is counted. This is the control."""
    price, out = 50.0, []
    for _ in range(DAYS):
        price *= 1 + rng.gauss(0, 0.02)
        out.append(max(price, 5.0))
    return out


SCENARIOS = {
    "rising": series_rising,
    "falling": series_falling,
    "flat": series_flat,
    "volatile": series_volatile,
    "seasonal_90d": series_seasonal,
    "mean_reverting": series_mean_reverting,
    "noise_control": series_noise,
}

CROPS = ["Onion Dry (Indian)", "Tomato Small(Local)"]  # storable vs perishable


def run_one(name, prices):
    """Return per decision gains (%) of following the signal vs sell today."""
    keep = shelf_life(name)
    max_hold = min(MAX_WAIT, keep)
    gains, waits, wait_gains = [], 0, []
    for t in range(LOOKBACK - 1, len(prices) - MAX_WAIT - 1):
        day, held = t, 0
        while True:
            window = prices[day - LOOKBACK + 1: day + 1]
            verdict, *_ = signal(name, window)
            if verdict == "WAIT" and held < max_hold:
                day += 1
                held += 1
                continue
            break
        realised = prices[day] * (1 - STORAGE_LOSS_PER_DAY) ** held
        gain = (realised - prices[t]) / prices[t] * 100
        gains.append(gain)
        if held:
            waits += 1
            wait_gains.append(gain)
    return {
        "decisions": len(gains),
        "waits": waits,
        "wait_share_pct": round(waits / len(gains) * 100, 1) if gains else 0,
        "mean_gain_pct": round(statistics.mean(gains), 3) if gains else 0,
        "median_gain_pct": round(statistics.median(gains), 3) if gains else 0,
        "mean_gain_when_waited_pct": round(statistics.mean(wait_gains), 3) if wait_gains else None,
        "win_rate_pct": round(sum(1 for g in gains if g > 0.01) / len(gains) * 100, 1) if gains else 0,
        "worst_gain_pct": round(min(gains), 2) if gains else 0,
        "best_gain_pct": round(max(gains), 2) if gains else 0,
    }


def main():
    print("KhetSense SYNTHETIC stress test (seed %d, %d days per scenario)" % (SEED, DAYS))
    print("Synthetic data only. This checks logic, it does not prove real earnings.")
    print("Lookback %d days, max wait %d days, storage loss %.1f%%/day while waiting."
          % (LOOKBACK, MAX_WAIT, STORAGE_LOSS_PER_DAY * 100))
    for crop in CROPS:
        print("\nCrop: %s (shelf life %d days)" % (crop, shelf_life(crop)))
        print("%-16s %9s %7s %9s %9s %13s %8s %8s" % (
            "scenario", "decisions", "waits", "mean%", "median%",
            "mean_wait%", "win%", "worst%"))
        for label, make in SCENARIOS.items():
            rng = random.Random(SEED + sum(ord(c) for c in label))
            r = run_one(crop, make(rng))
            mw = "n/a" if r["mean_gain_when_waited_pct"] is None else "%.3f" % r["mean_gain_when_waited_pct"]
            print("%-16s %9d %7d %9.3f %9.3f %13s %8.1f %8.2f" % (
                label, r["decisions"], r["waits"], r["mean_gain_pct"],
                r["median_gain_pct"], mw, r["win_rate_pct"], r["worst_gain_pct"]))


if __name__ == "__main__":
    main()
