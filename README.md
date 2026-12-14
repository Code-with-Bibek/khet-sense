# KhetSense — खेतसेन्स

**आज बेच्ने कि पर्खने? Sell today, or wait?**

KhetSense turns the Kalimati wholesale market's daily price list into one
simple answer for a Nepali farmer: sell now, wait a few days, or sell
wherever is easiest — with the reason in plain Nepali and English, and
the transport maths shown. Hackathon project #3 (after Aapda Desk and
SlopGate).

## Run it

```
python3 fetch_prices.py   # refresh today's Kalimati list (optional; a dated snapshot is included)
python3 server.py         # then open http://localhost:8002
python3 collect_history.py --fetch   # append today to data/price_history.csv (daily habit)
python3 backtest.py         # synthetic stress test, labelled synthetic
python3 -m unittest discover -s tests   # 22 tests
```

Python standard library only. No dependencies, no keys, $0.

## How it works

1. **Real prices.** `fetch_prices.py` pulls the Kalimati Fruits and
   Vegetables Market Development Board daily wholesale list (republished
   by Artha Kendra) and caches it date-stamped in
   `data/kalimati_snapshot.json`. Included snapshot: **14 Dec 2026,
   115 items**. Collected history in `data/price_history.csv` covers
   **4 dates**: 11 Dec (partial list, 43 items, minimum prices only
   via Artha Khabar, also in `data/kalimati_2026-12-11_partial.json`),
   and the full 115 item lists for 12, 13 and 14 Dec. The 13 Dec list
   was unchanged from 12 Dec for every item; 38 items changed on
   14 Dec. If a fetch fails, the cached list is used and
   its date is shown. Prices are never invented.
2. **Deterministic signal** (`khetsense.py`). From the price series it
   computes change, trend per day, and volatility, then applies plain
   rules: falling price → SELL; rising price + a crop that keeps →
   WAIT; rising but perishable → SELL (a good price today beats a
   spoiled crop); flat or wildly jumping → HOLD. With only one day of
   data it says so instead of pretending to see a trend.
3. **Transport awareness.** Enter your local price, quantity, and
   distance: KhetSense shows the trip cost (model: Rs 300 base +
   Rs 25/km, stated in the code and adjustable), cost per kg, and the
   total gain or loss of going to Kalimati vs selling locally.
4. **Phone-first UI.** Light, fast, Nepali first with an English
   toggle, big verdict, full price list below. Built for a cheap phone
   and a cooperative worker's desk.

Example on real 11 to 14 Dec data: onion minimum fell from Rs 62 to
Rs 58, then held at Rs 58 (−6.5% over 4 days) → **SELL NOW**; and
200 kg sold at Kalimati (14 Dec average Rs 59.33) instead of locally
at Rs 45, from 30 km away, nets about **Rs 1,816 more** after
transport.

## Honest limits

- The signal sees **prices only**. It cannot know weather, local
  demand, your crop's quality grade, or a road closure. It is a
  suggestion next to the agriculture technician, never a replacement.
- Trend quality grows with history: the collected data covers 4 dates
  (11 to 14 Dec 2026). That is still very short.
  The real backtest on the 2013–2023 Open Data Nepal series has not
  been run yet and no earnings claim is made. A labelled synthetic
  stress test has been run instead, and it found a weakness in
  volatile markets. Daily prices are now collected into
  `data/price_history.csv` so real history accumulates. See
  `VALIDATION.md` for the full honest status.
- Scraping is fragile by nature; the date-stamped cache is the fallback.
- Shelf-life and transport numbers are rough, stated constants — a
  cooperative should tune them to its own crops and roads.
- Advice wording has not yet been checked with farmers or extension
  workers. That conversation is the first post-hackathon step.

## Tests

22 unit tests: signal behaviour on synthetic series (rising, falling,
flat, volatile, perishable, single-point), transport maths, the
backtest protocol, history collection idempotency, and input guards.
The volatile test caught a real bug during development: a jumping
price could say WAIT. Fixed — volatility is now checked before any
WAIT. A later stress test showed that guard still fires too rarely in
short windows; that is documented in `VALIDATION.md`, not hidden.

## Licence

MIT. See `LICENSE`.
