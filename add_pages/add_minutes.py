import streamlit as st
import pandas as pd
import numpy as np
from py import (
    data_source,
    game_summary_data as game_summary_cache,
    minutes_data as minutes_data_cache,
    reference_data,
    sql,
    utils as ut,
)
from py.game_clock import (
    clock_seconds_remaining,
    game_duration_seconds,
    get_period_durations,
)
pd.options.mode.chained_assignment = None

sql_lite_connect = data_source.get_database_url()

# ----------------------------------------------------------------------------
@st.cache_data
def get_season_data(games, players, season):

    games_season = games[games['SEASON'] == season]
    players_season = players[players['YEAR'] == season]

    games_season['LABEL'] = (
        games_season['OPPONENT'] + ' - ' + games_season['DATE']
    )
    games_season['DATE_DTTM'] = pd.to_datetime(games_season['DATE'])
    games_season = games_season.sort_values(by='DATE_DTTM', ascending=False)
    return games_season, players_season

# ----------------------------------------------------------------------------
@st.cache_data
def get_selected_game(games_season, game_select):
    game_val_opp = game_select.split(' - ')[0]
    game_val_date = game_select.split(' - ')[1]
    this_game = games_season[
        (games_season['OPPONENT']==game_val_opp)
        & (games_season['DATE']==game_val_date)
    ]
    return this_game

# ----------------------------------------------------------------------------

players = reference_data.get_players(sql_lite_connect)
players = players[players['NUMBER'] != '0']
games = reference_data.get_games(sql_lite_connect)

my_season_options = (
        games['SEASON'].sort_values(ascending=False).unique().tolist()
    )
st.set_page_config(page_title='Add Minutes', layout='wide')
st.title('Add Minutes')
st.caption('Record when a player enters and exits, plus the score at each substitution.')
st.subheader('Game and clock')
season_col, game_col = st.columns(2)

with season_col:
    season = st.radio(
        label='Season',
        options=my_season_options,
        horizontal=True,
    )

games_season, players_season = get_season_data(
    games=games, players=players, season=season
)
players_season = players_season[players_season['NUMBER'] != 0]
my_game_options = games_season['LABEL'].unique().tolist()

with game_col:
    game_select = st.selectbox(
        label='Game', options=my_game_options
    )

this_game = get_selected_game(
    games_season=games_season, game_select=game_select
)
game_row = this_game.iloc[0]
game_id = game_row['GAME_ID']
game_key = str(game_id)

stored_period_type = str(game_row['PERIOD_TYPE']).upper()
if stored_period_type not in {'HALVES', 'QUARTERS'}:
    stored_period_type = 'HALVES'
stored_period_minutes = (
    int(game_row['PERIOD_MINUTES'])
    if pd.notna(game_row['PERIOD_MINUTES'])
    else 18
)
stored_overtime_periods = (
    int(game_row['OVERTIME_PERIODS'])
    if pd.notna(game_row['OVERTIME_PERIODS'])
    else 0
)
stored_overtime_minutes = (
    int(game_row['OVERTIME_MINUTES'])
    if pd.notna(game_row['OVERTIME_MINUTES'])
    else 4
)

st.subheader('Game timing')
clock_format_col, clock_length_col, overtime_count_col, overtime_length_col = (
    st.columns(4)
)
period_type_key = f'game_period_type_{game_key}'
if period_type_key not in st.session_state:
    st.session_state[period_type_key] = stored_period_type
with clock_format_col:
    period_type = st.segmented_control(
        label='Periods',
        options=['HALVES', 'QUARTERS'],
        format_func=lambda value: value.title(),
        required=True,
        key=period_type_key,
    )

period_minutes_key = f'game_period_minutes_{game_key}_{period_type}'
if period_minutes_key not in st.session_state:
    default_period_minutes = (
        stored_period_minutes
        if period_type == stored_period_type
        else (18 if period_type == 'HALVES' else 8)
    )
    st.session_state[period_minutes_key] = default_period_minutes
with clock_length_col:
    period_minutes = st.number_input(
        label='Minutes per half/quarter',
        min_value=1,
        max_value=30,
        step=1,
        key=period_minutes_key,
    )

overtime_periods_key = f'game_overtime_periods_{game_key}'
if overtime_periods_key not in st.session_state:
    st.session_state[overtime_periods_key] = stored_overtime_periods
with overtime_count_col:
    overtime_periods = st.number_input(
        label='Overtime periods (0 = none)',
        min_value=0,
        max_value=10,
        step=1,
        key=overtime_periods_key,
    )

overtime_minutes_key = f'game_overtime_minutes_{game_key}'
if overtime_minutes_key not in st.session_state:
    st.session_state[overtime_minutes_key] = stored_overtime_minutes
with overtime_length_col:
    overtime_minutes = st.number_input(
        label='Minutes per overtime period',
        min_value=1,
        max_value=20,
        step=1,
        key=overtime_minutes_key,
    )

period_durations = get_period_durations(
    period_type,
    period_minutes,
    overtime_periods,
    overtime_minutes,
)
period_count = 2 if period_type == 'HALVES' else 4
period_name = 'Half' if period_type == 'HALVES' else 'Quarter'
period_options = [
    f'{period_name} {period_number}'
    for period_number in range(1, period_count + 1)
]
period_options.extend(
    f'Overtime {period_number}'
    for period_number in range(1, overtime_periods + 1)
)
st.caption(
    f'Total game time: {game_duration_seconds(period_durations) // 60} minutes. '
    'Clock entries are time remaining in the selected period.'
)

save_clock_settings = st.button('Save game timing')
if save_clock_settings:
    with data_source.connect(sql_lite_connect) as conn:
        conn.execute(
            sql.update_game_clock_sql(),
            (
                period_type,
                int(period_minutes),
                int(overtime_periods),
                int(overtime_minutes),
                str(game_id),
            ),
        )
        conn.commit()
    reference_data.get_games.clear()
    minutes_data_cache.clear_minutes_data_caches()
    game_summary_cache.get_game_summary_data.clear()
    st.success(f'Game timing saved for {game_select}.')

player_values = players_season['NUMBER'].astype(int).sort_values().tolist()

@st.fragment
def add_minutes_entry_form(
    player_values,
    game_id,
    game_key,
    period_type,
    period_minutes,
    overtime_periods,
    overtime_minutes,
    period_options,
    period_durations,
):
    clock_context = (
        f'{game_key}_{period_type}_{period_minutes}_'
        f'{overtime_periods}_{overtime_minutes}'
    )

    with st.form(key='minutes_form', clear_on_submit=False):
        st.subheader('Player and substitution details')
        player_val = st.radio(
            label='Player',
            options=player_values,
            horizontal=True,
            key=f'minutes_player_{game_key}',
        )

        entry_period_col, entry_min_col, entry_sec_col, team_score_in, opp_score_in = (
            st.columns(5)
        )
        with entry_period_col:
            period_in = st.radio(
                label='Period entered',
                options=period_options,
                key=f'minutes_period_in_{clock_context}',
                horizontal=True,
            )
        with entry_min_col:
            minutes = st.number_input(
                label='Minutes remaining',
                min_value=0,
                max_value=max(period_durations),
                value=0,
                step=1,
                key=f'minutes_in_{clock_context}',
            )
        with entry_sec_col:
            seconds = st.number_input(
                label='Seconds remaining',
                min_value=0,
                max_value=59,
                value=0,
                step=1,
                key=f'seconds_in_{clock_context}',
            )
        with team_score_in:
            points_in = st.number_input(
                label='Team points when entered', min_value=0, value=0, step=1
            )
        with opp_score_in:
            opp_points_in = st.number_input(
                label='Opponent points when entered',
                min_value=0,
                value=0,
                step=1
            )

        st.divider()
        st.subheader('Exit details')
        exit_period_col, exit_min_col, exit_sec_col, team_score_out, opp_score_out = (
            st.columns(5)
        )
        with exit_period_col:
            period_out = st.radio(
                label='Period exited',
                options=period_options,
                key=f'minutes_period_out_{clock_context}',
                horizontal=True,
            )
        with exit_min_col:
            minutes_out = st.number_input(
                label='Minutes remaining',
                min_value=0,
                max_value=max(period_durations),
                value=0,
                step=1,
                key=f'minutes_out_{clock_context}',
            )
        with exit_sec_col:
            seconds_out = st.number_input(
                label='Seconds remaining',
                min_value=0,
                max_value=59,
                value=0,
                step=1,
                key=f'seconds_out_{clock_context}',
            )

        with team_score_out:
            points_out = st.number_input(
                label='Team points when exited', min_value=0, value=0, step=1
            )
        with opp_score_out:
            opp_points_out = st.number_input(
                label='Opponent points when exited',
                min_value=0,
                value=0,
                step=1
            )

        add_minutes = st.form_submit_button(
            label='Add minutes', type='primary'
        )
        if add_minutes:
            entry_period_index = period_options.index(period_in)
            exit_period_index = period_options.index(period_out)
            try:
                time_in = clock_seconds_remaining(
                    entry_period_index,
                    minutes,
                    seconds,
                    period_durations,
                )
                time_out = clock_seconds_remaining(
                    exit_period_index,
                    minutes_out,
                    seconds_out,
                    period_durations,
                )
            except ValueError as error:
                st.error(str(error))
            else:
                if time_in < time_out:
                    st.error('Exit time must be later in the game than entry time.')
                else:
                    with data_source.connect(sql_lite_connect) as conn:
                        conn.execute(
                            sql.update_game_clock_sql(),
                            (
                                period_type,
                                int(period_minutes),
                                int(overtime_periods),
                                int(overtime_minutes),
                                str(game_id),
                            ),
                        )
                        conn.execute(
                            sql.insert_minutes_sql(),
                            (
                                str(game_id),
                                str(player_val),
                                int(time_in),
                                int(time_out),
                                int(points_in),
                                int(points_out),
                                int(opp_points_in),
                                int(opp_points_out),
                            ),
                        )
                        conn.commit()
                    reference_data.get_games.clear()
                    minutes_data_cache.clear_minutes_data_caches()
                    game_summary_cache.get_game_summary_data.clear()
                    st.success(
                        f'Minutes added for Player {player_val} in Game {game_id} '
                        f'from {time_in} seconds to {time_out} seconds with '
                        f'team points {points_in} to {points_out} and opponent points '
                        f'{opp_points_in} to {opp_points_out}.'
                    )


add_minutes_entry_form(
    player_values=player_values,
    game_id=game_id,
    game_key=game_key,
    period_type=period_type,
    period_minutes=period_minutes,
    overtime_periods=overtime_periods,
    overtime_minutes=overtime_minutes,
    period_options=period_options,
    period_durations=period_durations,
)
