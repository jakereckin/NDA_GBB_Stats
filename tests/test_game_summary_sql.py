import sqlite3
import unittest

from py import sql


class GameSummarySqlTests(unittest.TestCase):
    def test_game_summary_limits_minutes_fallback_to_game_roster_and_season(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        connection.executescript(
            """
            CREATE TABLE GAMES (
                GAME_ID INTEGER,
                SEASON INTEGER,
                OPPONENT TEXT,
                LOCATION TEXT,
                DATE TEXT
            );
            CREATE TABLE PLAYERS (
                NUMBER INTEGER,
                FIRST_NAME TEXT,
                LAST_NAME TEXT,
                YEAR INTEGER
            );
            CREATE TABLE GAME_SUMMARY (
                PLAYER_ID INTEGER,
                GAME_ID INTEGER,
                TWO_FGM INTEGER,
                TWO_FGA INTEGER,
                THREE_FGM INTEGER,
                THREE_FGA INTEGER,
                FTM INTEGER,
                FTA INTEGER,
                OFFENSIVE_REBOUNDS INTEGER,
                DEFENSIVE_REBOUNDS INTEGER,
                ASSISTS INTEGER,
                STEALS INTEGER,
                BLOCKS INTEGER,
                TURNOVER INTEGER,
                FOULS INTEGER
            );
            CREATE TABLE MINUTES_PLAYED (
                PLAYER_ID INTEGER,
                GAME_ID INTEGER,
                MINUTES_PLAYED REAL
            );
            """
        )
        connection.executemany(
            "INSERT INTO GAMES VALUES (?, ?, ?, ?, ?)",
            [
                (1, 2025, "Opponent A", "Home", "2025-01-01"),
                (2, 2025, "Opponent B", "Away", "2025-01-08"),
                (3, 2024, "Opponent C", "Home", "2024-01-08"),
            ],
        )
        connection.executemany(
            "INSERT INTO PLAYERS VALUES (?, ?, ?, ?)",
            [
                (11, "Player", "One", 2025),
                (12, "Player", "Two", 2025),
                (11, "Player", "One", 2024),
            ],
        )
        empty_stats = (0,) * 13
        connection.executemany(
            """
            INSERT INTO GAME_SUMMARY (
                PLAYER_ID, GAME_ID, TWO_FGM, TWO_FGA, THREE_FGM, THREE_FGA,
                FTM, FTA, OFFENSIVE_REBOUNDS, DEFENSIVE_REBOUNDS, ASSISTS,
                STEALS, BLOCKS, TURNOVER, FOULS
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (11, 1, *empty_stats),
                (12, 1, *empty_stats),
                (11, 2, *empty_stats),
            ],
        )
        connection.executemany(
            "INSERT INTO MINUTES_PLAYED VALUES (?, ?, ?)",
            [
                (11, 2, 20),
                (11, 2, 40),
                (11, 3, 100),
            ],
        )

        rows = connection.execute(
            sql.get_game_summary_sql(game_id=1), (1,)
        ).fetchall()

        self.assertEqual({row["GAME_ID"] for row in rows}, {1})
        minutes_by_player = {
            row["PLAYER_ID"]: row["MINUTES_PLAYED"] for row in rows
        }
        self.assertEqual(minutes_by_player[11], 30)
        self.assertEqual(minutes_by_player[12], 0)

        all_rows = connection.execute(sql.get_game_summary_sql()).fetchall()
        self.assertEqual({row["GAME_ID"] for row in all_rows}, {1, 2})
        connection.close()


if __name__ == "__main__":
    unittest.main()
