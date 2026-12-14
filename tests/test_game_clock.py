import sqlite3
import unittest

from py import sql
from py.game_clock import (
    clock_seconds_remaining,
    game_duration_seconds,
    get_period_durations,
)


class GameClockTests(unittest.TestCase):
    def test_minutes_query_defaults_missing_game_clock_settings(self):
        connection = sqlite3.connect(":memory:")
        connection.executescript(
            """
            CREATE TABLE MINUTES (
                PLAYER_ID TEXT, GAME_ID TEXT, TIME_IN INTEGER, TIME_OUT INTEGER,
                TEAM_POINT_IN INTEGER, TEAM_POINT_OUT INTEGER,
                OPP_POINT_IN INTEGER, OPP_POINT_OUT INTEGER
            );
            CREATE TABLE GAMES (
                GAME_ID TEXT, OPPONENT TEXT, DATE TEXT, SEASON INTEGER,
                PERIOD_TYPE TEXT, PERIOD_MINUTES INTEGER,
                OVERTIME_PERIODS INTEGER, OVERTIME_MINUTES INTEGER
            );
            CREATE TABLE PLAYERS (
                NUMBER TEXT, FIRST_NAME TEXT, LAST_NAME TEXT, YEAR INTEGER
            );
            INSERT INTO GAMES VALUES ('game-1', 'Opponent', '12/14/2026', 2026,
                                      NULL, NULL, NULL, NULL);
            INSERT INTO PLAYERS VALUES ('1', 'Test', 'Player', 2026);
            INSERT INTO MINUTES VALUES ('1', 'game-1', 1800, 900, 0, 5, 0, 2);
            """
        )

        row = connection.execute(sql.view_minutes_sql()).fetchone()

        self.assertEqual(row[-4:], ("HALVES", 18, 0, 4))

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
