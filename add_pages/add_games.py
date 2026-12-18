import streamlit as st
import pandas as pd
from py import (
    data_source,
    game_summary_data as game_summary_cache,
    minutes_data as minutes_data_cache,
    reference_data,
    sql,
)
pd.options.mode.chained_assignment = None


sql_lite_connect = data_source.get_database_url()


st.set_page_config(page_title='Add Games', layout='wide')
st.title('Add Games')
st.caption('Create, edit, or remove a game record used throughout the analytics pages.')

games = reference_data.get_games(sql_lite_connect)
games = games.sort_values(by='SEASON', ascending=False).reset_index(drop=True)
seasons = games['SEASON'].unique().tolist()

selected_season = st.pills(
    label='Season',
    #placeholder='Enter Season',
    options=seasons
)
add_new_season = st.text_input('Or Add New Season')

if add_new_season != '':
    selected_season = add_new_season

games = (
    games[games['SEASON'] == selected_season]
    .sort_values(by='GAME_ID', ascending=True)
    .reset_index(drop=True)
)
if len(games) > 0:

    st.subheader(f'Latest game in {selected_season}')
    last_game = games.tail(1)
    st.write(
        f"{last_game['GAME_ID'].values[0]} - {last_game['OPPONENT'].values[0]}"
    )
else:
    st.subheader(f'No games found for {selected_season}')

if selected_season:
    st.subheader('Game timing')
    period_type_key = 'new_game_period_type'
    if period_type_key not in st.session_state:
        st.session_state[period_type_key] = 'HALVES'
    period_type = st.segmented_control(
        label='Periods',
        options=['HALVES', 'QUARTERS'],
        format_func=lambda value: value.title(),
        required=True,
        key=period_type_key,
    )

    period_minutes_key = f'new_game_period_minutes_{period_type}'
    if period_minutes_key not in st.session_state:
        st.session_state[period_minutes_key] = (
            18 if period_type == 'HALVES' else 8
        )
    if 'new_game_overtime_periods' not in st.session_state:
        st.session_state['new_game_overtime_periods'] = 0
    if 'new_game_overtime_minutes' not in st.session_state:
        st.session_state['new_game_overtime_minutes'] = 4

    timing_col_one, timing_col_two, timing_col_three = st.columns(3)
    with timing_col_one:
        period_minutes = st.number_input(
            label='Minutes per half/quarter',
            min_value=1,
            max_value=30,
            step=1,
            key=period_minutes_key,
        )
    with timing_col_two:
        overtime_periods = st.number_input(
            label='Overtime periods (0 = none)',
            min_value=0,
            max_value=10,
            step=1,
            key='new_game_overtime_periods',
        )
    with timing_col_three:
        overtime_minutes = st.number_input(
            label='Minutes per overtime period',
            min_value=1,
            max_value=20,
            step=1,
            key='new_game_overtime_minutes',
        )

    with st.form(key='add_games'):
        left_row_one, right_row_one = st.columns(2)
        left_row_two, right_row_two = st.columns(2)

        with left_row_one:
            game_id = st.text_input(
                label='Game ID', placeholder='Enter game ID'
            )
        with right_row_one:
            opponent = st.text_input(
                label='Opponent', placeholder='Enter opponent'
            )

        with left_row_two:
            location = st.radio(
                label='Location',
                options=['Home', 'Away', 'Neutral'],
                horizontal=True
            )
        
        with right_row_two:
            date = st.text_input(
                label='Date',
                placeholder='MM/DD/YYYY',
                value=pd.to_datetime('today').strftime('%m/%d/%Y'),
            )
        season = selected_season

        save = st.form_submit_button(
            label='Add game', key='add_game_btn', type='primary'
        )

        if save:
            with data_source.connect(sql_lite_connect) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    sql=sql.insert_game_sql(),
                    parameters=(
                        str(game_id),
                        str(opponent),
                        str(location),
                        str(date),
                        str(season),
                        period_type,
                        int(period_minutes),
                        int(overtime_periods),
                        int(overtime_minutes),
                    ),
                )
                conn.commit()
                reference_data.get_games.clear()
                minutes_data_cache.clear_minutes_data_caches()
                game_summary_cache.get_game_summary_data.clear()
                st.success(f'Added {opponent} to the {season} schedule.')
            st.rerun()

    if not games.empty:
        st.subheader('Edit existing game')
        game_ids = games['GAME_ID'].tolist()
        game_id_key = f'edit_game_selection_{selected_season}'
        if (
            game_id_key not in st.session_state
            or st.session_state[game_id_key] not in game_ids
        ):
            st.session_state[game_id_key] = game_ids[0]
        edit_game_id = st.selectbox(
            label='Game to edit',
            options=game_ids,
            format_func=lambda value: (
                f"{value} - "
                f"{games.loc[games['GAME_ID'] == value, 'OPPONENT'].iloc[0]} - "
                f"{games.loc[games['GAME_ID'] == value, 'DATE'].iloc[0]}"
            ),
            key=game_id_key,
        )
        edit_game = games[games['GAME_ID'] == edit_game_id].iloc[0]
        edit_game_key = str(edit_game_id)

        edit_values = {
            'opponent': (
                str(edit_game['OPPONENT'])
                if pd.notna(edit_game['OPPONENT'])
                else ''
            ),
            'location': (
                str(edit_game['LOCATION'])
                if pd.notna(edit_game['LOCATION'])
                else 'Home'
            ),
            'date': (
                str(edit_game['DATE']) if pd.notna(edit_game['DATE']) else ''
            ),
            'season': (
                str(edit_game['SEASON'])
                if pd.notna(edit_game['SEASON'])
                else str(selected_season)
            ),
            'period_type': str(edit_game['PERIOD_TYPE']).upper(),
            'period_minutes': (
                int(edit_game['PERIOD_MINUTES'])
                if pd.notna(edit_game['PERIOD_MINUTES'])
                else 18
            ),
            'overtime_periods': (
                int(edit_game['OVERTIME_PERIODS'])
                if pd.notna(edit_game['OVERTIME_PERIODS'])
                else 0
            ),
            'overtime_minutes': (
                int(edit_game['OVERTIME_MINUTES'])
                if pd.notna(edit_game['OVERTIME_MINUTES'])
                else 4
            ),
        }
        if edit_values['period_type'] not in {'HALVES', 'QUARTERS'}:
            edit_values['period_type'] = 'HALVES'

        edit_widget_keys = {
            name: f'edit_game_{name}_{edit_game_key}'
            for name in edit_values
        }
        for name, value in edit_values.items():
            if edit_widget_keys[name] not in st.session_state:
                st.session_state[edit_widget_keys[name]] = value

        edit_location_options = ['Home', 'Away', 'Neutral']
        if st.session_state[edit_widget_keys['location']] not in edit_location_options:
            edit_location_options.append(
                st.session_state[edit_widget_keys['location']]
            )

        with st.form(key=f'edit_game_form_{edit_game_key}'):
            edit_col_one, edit_col_two = st.columns(2)
            with edit_col_one:
                edit_opponent = st.text_input(
                    label='Opponent',
                    key=edit_widget_keys['opponent'],
                )
                edit_location = st.selectbox(
                    label='Location',
                    options=edit_location_options,
                    key=edit_widget_keys['location'],
                )
                edit_date = st.text_input(
                    label='Date',
                    key=edit_widget_keys['date'],
                )
                edit_season = st.text_input(
                    label='Season',
                    key=edit_widget_keys['season'],
                )
            with edit_col_two:
                edit_period_type = st.segmented_control(
                    label='Periods',
                    options=['HALVES', 'QUARTERS'],
                    format_func=lambda value: value.title(),
                    required=True,
                    key=edit_widget_keys['period_type'],
                )
                edit_period_minutes = st.number_input(
                    label='Minutes per half/quarter',
                    min_value=1,
                    max_value=30,
                    step=1,
                    key=edit_widget_keys['period_minutes'],
                )
                edit_overtime_periods = st.number_input(
                    label='Overtime periods (0 = none)',
                    min_value=0,
                    max_value=10,
                    step=1,
                    key=edit_widget_keys['overtime_periods'],
                )
                edit_overtime_minutes = st.number_input(
                    label='Minutes per overtime period',
                    min_value=1,
                    max_value=20,
                    step=1,
                    key=edit_widget_keys['overtime_minutes'],
                )

            edit_save_col, edit_delete_col = st.columns(2)
            with edit_save_col:
                edit_save = st.form_submit_button(
                    label='Save changes',
                    key=f'edit_game_save_{edit_game_key}',
                    type='primary',
                )
            with edit_delete_col:
                edit_delete = st.form_submit_button(
                    label='Delete game',
                    key=f'edit_game_delete_{edit_game_key}',
                )

        if edit_save:
            with data_source.connect(sql_lite_connect) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    sql=sql.update_game_sql(),
                    parameters=(
                        str(edit_opponent),
                        str(edit_location),
                        str(edit_date),
                        str(edit_season),
                        edit_period_type,
                        int(edit_period_minutes),
                        int(edit_overtime_periods),
                        int(edit_overtime_minutes),
                        str(edit_game_id),
                    ),
                )
                conn.commit()
                reference_data.get_games.clear()
                minutes_data_cache.clear_minutes_data_caches()
                game_summary_cache.get_game_summary_data.clear()
                st.success(f'Saved changes to game {edit_game_id}.')
            st.rerun()

        if edit_delete:
            with data_source.connect(sql_lite_connect) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    sql=sql.delete_game_sql(),
                    parameters=(str(edit_game_id),),
                )
                conn.commit()
                reference_data.get_games.clear()
                minutes_data_cache.clear_minutes_data_caches()
                game_summary_cache.get_game_summary_data.clear()
                st.success(f'Deleted game {edit_game_id}.')
            st.rerun()
