import unittest

from py.game_clock import (
    clock_seconds_remaining,
    game_duration_seconds,
    get_period_durations,
)


class GameClockTests(unittest.TestCase):
    def test_halves_include_configured_overtime_in_total_game_time(self):
        periods = get_period_durations("HALVES", 18, 2, 4)

        self.assertEqual(periods, [18, 18, 4, 4])
        self.assertEqual(game_duration_seconds(periods), 44 * 60)

    def test_quarter_clock_includes_remaining_periods_and_overtime(self):
        periods = get_period_durations("QUARTERS", 8, 1, 4)

        self.assertEqual(
            clock_seconds_remaining(0, 6, 0, periods),
            34 * 60,
        )
        self.assertEqual(
            clock_seconds_remaining(4, 2, 30, periods),
            2 * 60 + 30,
        )

    def test_clock_value_cannot_exceed_selected_period(self):
        periods = get_period_durations("HALVES", 18, 0, 4)

        with self.assertRaisesRegex(ValueError, "exceeds"):
            clock_seconds_remaining(1, 18, 1, periods)


if __name__ == "__main__":
    unittest.main()
