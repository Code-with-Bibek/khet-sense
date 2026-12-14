# KhetSense validation — honest status, 12 Dec 2026

**Bottom line:** the sell/wait signal has **not** been backtested on real
historical prices yet. What exists today is (1) a clearly labelled
synthetic stress test that found real weaknesses, (2) two real days of
Kalimati prices in the app, and (3) a daily collection script, already
run, that builds the real history from now on. Nobody should claim
"this advice earns X% more" until the real backtest below is run.

## 1. Attempt to get real historical data (12 Dec 2026)

The historical series exists and is public:

- **Open Data Nepal, "Kalimati Tarkari Market Dataset"** — daily
  wholesale records, June 2013 to September 2023, about 280,900
  commodity-day records, 136 commodities, fields: commodity, date,
  unit, minimum, maximum, average price. Two CSV resources: June 2013
  to May 2021, and May 2021 to September 2023 (4.3 MB). Published in
  the name of the Kalimati Fruits and Vegetable Market Development
  Board, reported as CC-BY.
  http://opendatanepal.com/dataset/kalimati-tarkari-dataset/1095e921-51ae-47b7-a501-9da185c0644e
- The same series is mirrored on Kaggle ("Fruits and Vegetables Prices
  2013-2023", `kalimati_tarkari_dataset_cleaned.csv`, 9.65 MB):
  https://www.kaggle.com/datasets/akoirala111/fruits-and-vegetables-prices-2013-2023
- It is used by published research, which corroborates the shape and
  coverage: https://arxiv.org/abs/2605.30720
- Annual averages computed from it (potato, onion, tomato, 2014–2022)
  are summarised at
  https://amarnepal.com/topics/kalimati-market-hub-nepals-vegetable-and-fruit-wholesale-market

**Why it was not obtained in this session:** the Open Data Nepal dataset
page is JavaScript-rendered and returned no download links to a text
fetch (and the older cited dataset URL returned 404); Kaggle downloads
need an account; a GitHub mirror carrying the CSV was located but its
contents were not processed in this session. So the honest verdict is
"obtainable with a manual download, not obtained here" — not
"unavailable".

**Exact next step (manual, about 10 minutes):** download the two CSVs
from the Open Data Nepal page above in a normal browser, put them in
`data/history/` (do not commit them until the licence line on the page
is confirmed), then run the same protocol as `backtest.py` per crop:
7-day lookback, signal decides, WAIT holds day by day up to shelf life,
0.5%/day storage loss, baseline is sell today. `run_one()` in
`backtest.py` already takes any plain price list, so the real run is a
data-loading exercise, not new logic. Report per crop, per year, with
the wait share and the worst case next to the mean.

## 2. Synthetic stress test (labelled synthetic — logic check only)

Run it yourself: `python3 backtest.py` (fixed seed 20261212, identical
output every run, verified by checksum).

Protocol: 730 synthetic days per scenario; a farmer ready on day *t*
sees only the last 7 days; SELL/HOLD sells that day; WAIT holds one day
and re-asks, at most 7 days and never past shelf life; waiting loses
0.5% of quantity per day; baseline is sell today; 716 overlapping
decisions per scenario (not independent seasons — stated, not hidden).

Onion (storable, 60-day shelf life), gain vs sell-today baseline:

| Scenario | Waits / 716 | Mean gain | Mean gain when waited | Worst decision |
|---|---|---|---|---|
| Rising (+1.2%/day drift) | 129 | +0.36% | +1.97% | −1.04% |
| Falling (−1.2%/day drift) | 0 | 0.00% | n/a | 0.00% |
| Flat | 0 | 0.00% | n/a | 0.00% |
| Seasonal (90-day wave) | 213 | +2.18% | +7.31% | −9.86% |
| Volatile (9% daily swings) | 202 | −0.97% | −3.43% | −34.10% |
| Mean-reverting | 123 | −0.82% | −4.76% | −14.46% |
| Noise control (no drift) | 30 | −0.11% | −2.63% | −5.86% |

Tomato (perishable, 4-day shelf life): **never waits in any scenario**,
so it always equals the baseline exactly. That is the design working —
a rising price on a crop that spoils in 4 days still says SELL — but it
also means KhetSense currently adds nothing beyond "sell now" for
perishables. The transport maths is where it helps those farmers.

### What this does and does not prove

- It **does** prove the logic is conservative where it should be:
  falling and flat markets never trigger a wait, perishables never
  wait, and in a pure-noise market waits are rare (30/716).
- It **does not** prove real earnings. Rising and seasonal synthetic
  series flatter a trend-following signal by construction. The
  +7.31% seasonal number must never be quoted as expected performance.
- It **found a real weakness**: in volatile and mean-reverting markets,
  waiting lost money (−3.43% and −4.76% on waited decisions). The
  volatility guard (`vol > 0.15`, standard deviation over mean price)
  rarely fires inside a 7-day window — in the volatile scenario the
  median window volatility was 0.078, well under the threshold — so
  jumpy markets still produce WAIT advice. A principled candidate fix
  is volatility of daily percentage changes instead of price level,
  but the threshold must be chosen on the real 2013–2023 series, not
  tuned on synthetic data. Tuning on synthetic data and then reporting
  the improved synthetic score would be circular, so the engine was
  deliberately **not** changed.
- Mean reversion is the deeper risk: if real Kalimati prices mostly
  bounce back after a rise (plausible when a price spike pulls in
  supply), a momentum WAIT is wrong by design. Only the real series
  can settle which regime dominates, per crop. That is the single most
  important number the real backtest must produce.

## 3. Real data already in hand

- 12 Dec 2026 snapshot: 115 items, min/avg/max, via Artha Kendra's
  republication of the Board's daily list.
- 11 Dec 2026 partial: 43 items, minimum price only, via Artha Khabar.
- Verdicts on that real data: 5 SELL, 110 HOLD, 0 WAIT. Onion fell
  Rs 62 → Rs 58 minimum (−6.5%) → SELL. Cauliflower rose Rs 30 → Rs 35
  (+16.7%) but keeps only about 4 days → SELL. The other 72 items have
  one day of data, so the engine honestly says no trend can be judged.
  A demo day with no WAIT is normal for a conservative signal, and
  saying so is part of the pitch.

## 4. Data-collection plan (started today)

`collect_history.py` appends the snapshot to `data/price_history.csv`
(one row per crop per day: date, name, unit, min, avg, max, source).
It is idempotent — running it twice adds nothing the second time
(verified). First run, 12 Dec 2026: **158 rows added** (43 from 11 Dec,
115 from 12 Dec); second run: 0 added, 158 already present.

Daily habit from now on, each morning after the list is published:

```
python3 collect_history.py --fetch
```

- If the fetch fails, the cached snapshot is recorded instead and the
  failure is printed; a stale date in the CSV is visible, never hidden.
- Known caveat: the snapshot date is the fetch date. If the source page
  still shows yesterday's list, that row's date could be one day late.
  The source URL is stored on every row so any row can be audited.
- Milestones: 7 days → trend windows the engine was designed for;
  30 days → first honest check of WAIT frequency on real prices;
  90 days → first small real backtest; one season → per-crop verdicts.
  The 2013–2023 download in section 1 would jump straight to the last
  milestone and is still the fastest path.
- No scheduler has been installed and nothing runs automatically.
  Adding a daily cron is a decision for Jensen, not done here.
