import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "strategy.py"
SPEC = importlib.util.spec_from_file_location("strategy", MODULE_PATH)
strategy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(strategy)


class ScheduleTests(unittest.TestCase):
    def test_rebalances_on_day_zero_and_every_fifth_trading_day(self):
        self.assertEqual(
            [day for day in range(11) if strategy.should_rebalance(day, 5)],
            [0, 5, 10],
        )

    def test_refresh_rate_must_be_positive(self):
        with self.assertRaises(ValueError):
            strategy.should_rebalance(0, 0)


if __name__ == "__main__":
    unittest.main()
