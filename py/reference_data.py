import streamlit as st

from py import data_source, sql


@st.cache_data(show_spinner=False, max_entries=1)
def get_players(connection: str):
    return data_source.run_query(
        sql=sql.get_players_sql(),
        connection=connection,
    )


@st.cache_data(show_spinner=False, max_entries=1)
def get_games(connection: str):
    return data_source.run_query(
        sql=sql.get_games_sql(),
        connection=connection,
    )
