import unittest

from thermoforge.models import ProcessStream, StreamKind


class ProcessStreamTests(unittest.TestCase):
    def test_hot_stream_heat_duty_and_temperature_shift(self):
        stream = ProcessStream("H1", StreamKind.HOT, 180, 60, 3.2)
        self.assertAlmostEqual(stream.heat_duty_kw, 384.0)
        self.assertEqual(stream.shifted_temperatures(10), (175.0, 55.0))

    def test_cold_stream_shift_moves_temperature_up(self):
        stream = ProcessStream("C1", "cold", 25, 135, 2.5)
        self.assertEqual(stream.shifted_temperatures(10), (30.0, 140.0))

    def test_stream_direction_and_cp_are_validated(self):
        with self.assertRaisesRegex(ValueError, "must cool"):
            ProcessStream("bad hot", "hot", 50, 80, 1.0)
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            ProcessStream("bad cp", "cold", 20, 40, 0)


if __name__ == "__main__":
    unittest.main()
