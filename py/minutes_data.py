import streamlit as st

from py import data_source, sql


@st.cache_data(show_spinner=True, max_entries=1)
def get_minutes_data(connection: str):
    return data_source.run_query(
        sql=sql.view_minutes_sql(),
        connection=connection,
    )
