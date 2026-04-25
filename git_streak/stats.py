"""Statistics calculation for git commit streaks."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Set


@dataclass
class StreakStats:
    """Commit streak statistics."""

    total_commits: int
    current_streak: int
    longest_streak: int
    current_streak_start: date | None
    longest_streak_start: date | None
    longest_streak_end: date | None
    commits_today: int
    commits_this_week: int
    commits_this_month: int
    first_commit_date: date | None
    last_commit_date: date | None
    commit_dates: Set[date]


def calculate_streaks(commit_dates: list[date]) -> StreakStats:
    """Calculate streak statistics from a list of commit dates.

    Args:
        commit_dates: List of dates when commits were made (may contain duplicates).

    Returns:
        StreakStats with all calculated metrics.
    """
    # Deduplicate dates
    unique_dates = set(commit_dates)
    total_commits = len(commit_dates)

    if not unique_dates:
        return StreakStats(
            total_commits=0,
            current_streak=0,
            longest_streak=0,
            current_streak_start=None,
            longest_streak_start=None,
            longest_streak_end=None,
            commits_today=0,
            commits_this_week=0,
            commits_this_month=0,
            first_commit_date=None,
            last_commit_date=None,
            commit_dates=set(),
        )

    sorted_dates = sorted(unique_dates)
    first_commit = sorted_dates[0]
    last_commit = sorted_dates[-1]

    today = date.today()
    yesterday = today - timedelta(days=1)

    # Current streak: count consecutive days ending at today or yesterday
    current_streak, current_streak_start = _calculate_current_streak(unique_dates, today)

    # Longest streak
    (
        longest_streak,
        longest_start,
        longest_end,
    ) = _calculate_longest_streak(unique_dates)

    # Commits by period
    commits_today = _count_by_date(commit_dates, today)
    commits_this_week = _count_this_week(commit_dates)
    commits_this_month = _count_this_month(commit_dates)

    return StreakStats(
        total_commits=total_commits,
        current_streak=current_streak,
        longest_streak=longest_streak,
        current_streak_start=current_streak_start,
        longest_streak_start=longest_start,
        longest_streak_end=longest_end,
        commits_today=commits_today,
        commits_this_week=commits_this_week,
        commits_this_month=commits_this_month,
        first_commit_date=first_commit,
        last_commit_date=last_commit,
        commit_dates=unique_dates,
    )


def _calculate_current_streak(dates: set[date], today: date) -> tuple[int, date | None]:
    """Calculate current consecutive commit streak.

    Counts backwards from today (or yesterday if no commit today).
    """
    if today in dates:
        cursor = today
    elif today - timedelta(days=1) in dates:
        cursor = today - timedelta(days=1)
    else:
        return 0, None

    streak = 0
    current = cursor
    while current in dates:
        streak += 1
        current = current - timedelta(days=1)
    return streak, cursor


def _calculate_longest_streak(
    dates: set[date],
) -> tuple[int, date | None, date | None]:
    """Find the longest consecutive streak in the date set."""
    if not dates:
        return 0, None, None

    sorted_dates = sorted(dates)
    longest = 1
    longest_start = sorted_dates[0]
    longest_end = sorted_dates[0]

    current_start = sorted_dates[0]
    current_count = 1

    for i in range(1, len(sorted_dates)):
        prev = sorted_dates[i - 1]
        curr = sorted_dates[i]
        if curr == prev + timedelta(days=1):
            current_count += 1
            if current_count > longest:
                longest = current_count
                longest_start = current_start
                longest_end = curr
        else:
            current_start = curr
            current_count = 1

    return longest, longest_start, longest_end


def _count_by_date(dates: list[date], target: date) -> int:
    """Count commits on a specific date."""
    return sum(1 for d in dates if d == target)


def _count_this_week(dates: list[date]) -> int:
    """Count commits in the current week (Monday to today)."""
    today = date.today()
    # Start of week (Monday)
    start_of_week = today - timedelta(days=today.weekday())
    return sum(1 for d in dates if start_of_week <= d <= today)


def _count_this_month(dates: list[date]) -> int:
    """Count commits in the current month."""
    today = date.today()
    return sum(1 for d in dates if d.year == today.year and d.month == today.month)
