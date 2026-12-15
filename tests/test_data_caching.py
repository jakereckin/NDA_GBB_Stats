import unittest
from unittest.mock import patch

import pandas as pd

from py import game_summary_data, minutes_data, reference_data


class SharedDataCacheTests(unittest.TestCase):
    def test_shared_database_loaders_cache_until_cleared(self):
        loaders = (
            reference_data.get_players,
            reference_data.get_games,
            minutes_data.get_minutes_data,
            game_summary_data.get_game_summary_data,
        )
        result = pd.DataFrame({"value": [1]})

        for index, loader in enumerate(loaders):
            connection = f"cache-test-{index}"
            loader.clear()
            with patch(
                "py.data_source.run_query",
                return_value=result,
            ) as run_query:
                loader(connection)
                loader(connection)
                self.assertEqual(run_query.call_count, 1)

                loader.clear()
                loader(connection)
                self.assertEqual(run_query.call_count, 2)

            loader.clear()


if __name__ == "__main__":
    unittest.main()
