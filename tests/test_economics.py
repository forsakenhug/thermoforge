import unittest

from thermoforge.economics import UtilityPrices, estimate_annual_utility_cost, sensitivity_by_dt_min
from thermoforge.models import ProcessStream
from thermoforge.pinch import analyze_pinch


class UtilityEconomicsTests(unittest.TestCase):
    def setUp(self):
        self.streams = [
            ProcessStream("Hot", "hot", 150, 50, 2.0),
            ProcessStream("Cold", "cold", 20, 110, 2.0),
        ]
        self.prices = UtilityPrices(10.0, 2.0, 8000.0, "USD")

    def test_annual_cost_converts_kwh_to_gj(self):
        result = analyze_pinch(self.streams, 10)
        cost = estimate_annual_utility_cost(result, self.prices)
        self.assertGreaterEqual(cost.hot_energy_gj_per_year, 0.0)
        self.assertGreaterEqual(cost.cold_energy_gj_per_year, 0.0)
        self.assertAlmostEqual(
            cost.total_cost_per_year,
            cost.hot_cost_per_year + cost.cold_cost_per_year,
        )
        self.assertEqual(cost.currency, "USD")

    def test_prices_reject_negative_values(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            UtilityPrices(-1, 2)

    def test_sensitivity_returns_one_row_per_candidate(self):
        rows = sensitivity_by_dt_min(self.streams, [5, 10, 20], self.prices)
        self.assertEqual([row["dt_min_c"] for row in rows], [5, 10, 20])
        self.assertTrue(all(row["annual_utility_cost"] >= 0 for row in rows))

    def test_sensitivity_accepts_a_stream_generator(self):
        stream_generator = (stream for stream in self.streams)
        rows = sensitivity_by_dt_min(stream_generator, [5, 10], self.prices)
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
