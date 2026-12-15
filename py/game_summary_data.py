import streamlit as st

from py import data_source, sql


@st.cache_data(show_spinner=False, ttl='15m', max_entries=1)
def get_game_summary_data(connection: str):
    return data_source.run_query(
        sql=sql.get_game_summary_sql(),
        connection=connection,
    )
