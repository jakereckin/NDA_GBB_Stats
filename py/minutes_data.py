import streamlit as st

from py import data_source, sql


@st.cache_data(show_spinner=True, max_entries=1)
def get_minutes_data(connection: str):
    return data_source.run_query(
        sql=sql.view_minutes_sql(),
        connection=connection,
    )


@st.cache_data(show_spinner=True, max_entries=1)
def get_minutes_game_options(connection: str):
    return data_source.run_query(
        sql=sql.view_minutes_game_options_sql(),
        connection=connection,
    )


@st.cache_data(show_spinner=True, max_entries=32)
def get_minutes_data_for_season(connection: str, season):
    return data_source.run_query(
        sql=sql.view_minutes_sql(season=season),
        connection=connection,
        params=(season,),
    )


@st.cache_data(show_spinner=True, max_entries=64)
def get_minutes_data_for_game(connection: str, game_id):
    return data_source.run_query(
        sql=sql.view_minutes_sql(game_id=game_id),
        connection=connection,
        params=(game_id,),
    )


def clear_minutes_data_caches():
    get_minutes_data.clear()
    get_minutes_game_options.clear()
    get_minutes_data_for_season.clear()
    get_minutes_data_for_game.clear()
