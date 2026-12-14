import csv, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from backtest import run_one, series_flat, series_rising
from collect_history import append_rows
from khetsense import advise
import random

class TestBacktestProtocol(unittest.TestCase):
    def test_perishable_never_waits(self):
        rng = random.Random(1)
        r = run_one("Tomato Small(Local)", series_rising(rng))
        self.assertEqual(r["waits"], 0)
        self.assertEqual(r["mean_gain_pct"], 0.0)
    def test_flat_baseline_equal(self):
        rng = random.Random(2)
        r = run_one("Onion Dry (Indian)", series_flat(rng))
        self.assertEqual(r["waits"], 0)
    def test_deterministic(self):
        a = run_one("Onion Dry (Indian)", series_rising(random.Random(3)))
        b = run_one("Onion Dry (Indian)", series_rising(random.Random(3)))
        self.assertEqual(a, b)

class TestCollectHistory(unittest.TestCase):
    def test_append_is_idempotent(self):
        rows = [{"date": "2026-12-12", "name": "Onion Dry (Indian)", "unit": "KG",
                 "min": 58.0, "avg": 60.0, "max": 62.0, "source": "test"}]
        with tempfile.TemporaryDirectory() as d:
            hist = Path(d) / "price_history.csv"
            self.assertEqual(append_rows(rows, hist), (1, 0))
            self.assertEqual(append_rows(rows, hist), (0, 1))
            with hist.open(newline="", encoding="utf-8") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1)

class TestAdviseGuards(unittest.TestCase):
    def test_zero_quantity_no_crash_no_transport(self):
        out = advise("Onion Dry (Indian)", [62, 58], 60, local_price=45,
                     quantity_kg=0, distance_km=30)
        self.assertNotIn("transport", out)
        self.assertEqual(out["verdict"], "SELL")
    def test_negative_distance_no_transport(self):
        out = advise("Onion Dry (Indian)", [62, 58], 60, local_price=45,
                     quantity_kg=200, distance_km=-5)
        self.assertNotIn("transport", out)
    def test_valid_transport_present(self):
        out = advise("Onion Dry (Indian)", [62, 58], 60, local_price=45,
                     quantity_kg=200, distance_km=30)
        self.assertEqual(out["transport"]["gain_total"], 1950.0)

if __name__ == "__main__":
    unittest.main()
