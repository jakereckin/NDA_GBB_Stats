def get_period_durations(
    period_type: str,
    period_minutes: int,
    overtime_periods: int,
    overtime_minutes: int,
) -> list[int]:
    normalized_type = period_type.upper()
    period_counts = {"HALVES": 2, "QUARTERS": 4}
    if normalized_type not in period_counts:
        raise ValueError("Period type must be HALVES or QUARTERS.")
    if period_minutes < 1:
        raise ValueError("Period length must be at least one minute.")
    if overtime_periods < 0:
        raise ValueError("Overtime periods cannot be negative.")
    if overtime_minutes < 1:
        raise ValueError("Overtime period length must be at least one minute.")

    return (
        [period_minutes] * period_counts[normalized_type]
        + [overtime_minutes] * overtime_periods
    )


def game_duration_seconds(period_durations: list[int]) -> int:
    return sum(period_durations) * 60


def clock_seconds_remaining(
    period_index: int,
    minutes_remaining: int,
    seconds_remaining: int,
    period_durations: list[int],
) -> int:
    if period_index < 0 or period_index >= len(period_durations):
        raise ValueError("Selected period is outside the configured game.")
    if minutes_remaining < 0 or not 0 <= seconds_remaining < 60:
        raise ValueError("Clock values must be non-negative and seconds below 60.")

    current_period_remaining = minutes_remaining * 60 + seconds_remaining
    if current_period_remaining > period_durations[period_index] * 60:
        raise ValueError("Clock value exceeds the selected period length.")

    later_periods = sum(period_durations[period_index + 1 :])
    return current_period_remaining + later_periods * 60
