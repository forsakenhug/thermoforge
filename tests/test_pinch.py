import unittest

from thermoforge.models import ProcessStream
from thermoforge.pinch import analyze_pinch


class PinchAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.balanced_streams = [
            ProcessStream("Hot", "hot", 150, 50, 2.0),
            ProcessStream("Cold", "cold", 20, 120, 2.0),
        ]

    def test_balanced_process_has_zero_utility_targets(self):
        result = analyze_pinch(self.balanced_streams, 10)
        self.assertAlmostEqual(result.hot_utility_kw, 0.0)
        self.assertAlmostEqual(result.cold_utility_kw, 0.0)
        self.assertAlmostEqual(result.total_hot_duty_kw, 200.0)
        self.assertAlmostEqual(result.total_cold_duty_kw, 200.0)

    def test_utility_targets_reconcile_with_process_energy_imbalance(self):
        streams = [
            ProcessStream("Hot", "hot", 150, 50, 2.0),
            ProcessStream("Cold", "cold", 20, 110, 2.0),
        ]
        result = analyze_pinch(streams, 10)
        self.assertAlmostEqual(result.cold_utility_kw - result.hot_utility_kw, 20.0)
        self.assertAlmostEqual(
            result.total_hot_duty_kw + result.hot_utility_kw,
            result.total_cold_duty_kw + result.cold_utility_kw,
        )

    def test_requires_both_hot_and_cold_streams(self):
        with self.assertRaisesRegex(ValueError, "one cold stream"):
            analyze_pinch([ProcessStream("Hot", "hot", 150, 50, 2.0)], 10)

    def test_rejects_nonpositive_minimum_approach(self):
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            analyze_pinch(self.balanced_streams, 0)

    def test_duplicate_names_are_rejected_case_insensitively(self):
        streams = [
            ProcessStream("H1", "hot", 150, 50, 2.0),
            ProcessStream("h1", "cold", 20, 100, 2.0),
        ]
        with self.assertRaisesRegex(ValueError, "unique"):
            analyze_pinch(streams, 10)


if __name__ == "__main__":
    unittest.main()
