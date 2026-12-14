from typing import Any, Optional, Sequence

import pandas as pd
import streamlit as st
import turso_serverless

DEFAULT_DATABASE_URL = "libsql://nda-gbb-jreckin.aws-us-east-2.turso.io"


def get_database_url() -> str:
    settings = st.secrets.get("nda_gbb_connection", {})
    return settings.get("DB_URL") or DEFAULT_DATABASE_URL


def connect(connection: Optional[str] = None) -> Any:
    settings = st.secrets.get("nda_gbb_connection", {})
    token = settings.get("DB_TOKEN")
    if not token:
        st.error(
            "Turso is not configured. Add [nda_gbb_connection].DB_TOKEN "
            "to your Streamlit secrets."
        )
        st.stop()
    return turso_serverless.connect(
        connection or get_database_url(),
        auth_token=token,
    )


def run_query(
    sql: str,
    connection: str,
    params: Optional[Sequence[Any]] = None,
) -> pd.DataFrame:
    """
    Runs a SQL query on the given Turso database connection.

    Args:
        sql (str): The SQL query to execute.
        connection (str): The Turso database URL.

    Returns:
        pd.DataFrame: The result of the SQL query as a
        pandas DataFrame.
    """
    with connect(connection) as conn:
        return pd.read_sql(sql, conn, params=params or [])