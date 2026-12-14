import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from khetsense import signal, trend, transport_net, shelf_life

class TestSignal(unittest.TestCase):
    def test_falling_sells(self):
        v, *_ = signal("Potato Red(Long)", [60, 58, 55, 52, 50])
        self.assertEqual(v, "SELL")
    def test_rising_storable_waits(self):
        v, *_ = signal("Potato Red(Long)", [40, 42, 44, 46, 48])
        self.assertEqual(v, "WAIT")
    def test_rising_perishable_sells(self):
        v, en, *_ = signal("Tomato Small(Local)", [15, 17, 19, 21, 23])
        self.assertEqual(v, "SELL"); self.assertIn("spoils", en)
    def test_flat_holds(self):
        v, *_ = signal("Onion Dry (Indian)", [60, 60, 61, 60, 60])
        self.assertEqual(v, "HOLD")
    def test_volatile_holds(self):
        v, *_ = signal("Potato Red(Long)", [40, 70, 35, 75, 42])
        self.assertEqual(v, "HOLD")
    def test_one_point_no_trend_claim(self):
        v, en, ne, f = signal("Potato Red(Long)", [47.5])
        self.assertEqual(v, "HOLD"); self.assertIsNone(f["change_pct"])
    def test_small_dip_not_panic(self):
        v, *_ = signal("Potato Red(Long)", [50, 50, 49.5, 50])
        self.assertEqual(v, "HOLD")
    def test_reasons_bilingual(self):
        _, en, ne, _ = signal("Potato Red(Long)", [60, 55, 50])
        self.assertTrue(en and ne and en != ne)
    def test_trend_direction(self):
        self.assertEqual(trend([10, 12, 14])["direction"], "rising")
        self.assertEqual(trend([14, 12, 10])["direction"], "falling")
        self.assertEqual(trend([10, 10, 10])["direction"], "flat")
    def test_shelf_life(self):
        self.assertGreater(shelf_life("Potato Red(Long)"), shelf_life("Spinach Leaf"))

class TestTransport(unittest.TestCase):
    def test_worth_it_big_load(self):
        r = transport_net(65, 40, 500, 30)  # trip 1050, 2.1/kg
        self.assertTrue(r["worth_it"]); self.assertAlmostEqual(r["gain_per_kg"], 22.9)
    def test_not_worth_it_small_load_far(self):
        r = transport_net(50, 45, 50, 80)   # trip 2300, 46/kg
        self.assertFalse(r["worth_it"])
    def test_breakeven(self):
        r = transport_net(60, 40, 100, 20)  # trip 800, diff 20 -> 40kg
        self.assertEqual(r["breakeven_kg"], 40.0)
    def test_local_better_no_breakeven(self):
        self.assertIsNone(transport_net(40, 45, 100, 10)["breakeven_kg"])
    def test_bad_quantity(self):
        with self.assertRaises(ValueError):
            transport_net(60, 40, 0, 10)

if __name__ == "__main__":
    unittest.main()
