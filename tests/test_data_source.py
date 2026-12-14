import unittest
from unittest.mock import patch

from py import data_source


class TursoConnectionTests(unittest.TestCase):
    @patch("py.data_source.turso_serverless.connect")
    @patch(
        "py.data_source.st.secrets",
        {
            "nda_gbb_connection": {
                "DB_TOKEN": "test-token",
                "DB_CONNECTION": "sqlitecloud://legacy-database",
            }
        },
    )
    def test_connect_uses_default_url_and_secret_token(self, connect):
        connection = data_source.connect()

        connect.assert_called_once_with(
            data_source.DEFAULT_DATABASE_URL,
            auth_token="test-token",
        )
        self.assertIs(connection, connect.return_value)


if __name__ == "__main__":
    unittest.main()
