"""Tests for git_streak stats module."""

from datetime import date, timedelta

import pytest

from git_streak.stats import (
    StreakStats,
    _calculate_current_streak,
    _calculate_longest_streak,
    _count_by_date,
    _count_this_month,
    _count_this_week,
    calculate_streaks,
)


class TestCalculateStreaks:
    """Test full streak calculation."""

    def test_no_commits(self):
        result = calculate_streaks([])
        assert result.total_commits == 0
        assert result.current_streak == 0
        assert result.longest_streak == 0

    def test_single_commit(self):
        d = date(2024, 1, 15)
        result = calculate_streaks([d])
        assert result.total_commits == 1
        assert result.current_streak == 1
        assert result.longest_streak == 1
        assert result.current_streak_start == d
        assert result.longest_streak_start == d
        assert result.longest_streak_end == d

    def test_consecutive_days(self):
        dates = [
            date(2024, 1, 1),
            date(2024, 1, 2),
            date(2024, 1, 3),
            date(2024, 1, 4),
            date(2024, 1, 5),
        ]
        result = calculate_streaks(dates)
        assert result.current_streak == 5
        assert result.longest_streak == 5
        assert result.longest_streak_start == date(2024, 1, 1)
        assert result.longest_streak_end == date(2024, 1, 5)

    def test_gap_in_commits(self):
        dates = [
            date(2024, 1, 1),
            date(2024, 1, 2),
            # gap on Jan 3
            date(2024, 1, 4),
            date(2024, 1, 5),
        ]
        result = calculate_streaks(dates)
        assert result.longest_streak == 2
        assert result.longest_streak_start == date(2024, 1, 4)
        assert result.longest_streak_end == date(2024, 1, 5)

    def test_multiple_streaks(self):
        # First streak: Jan 1-3 (3 days)
        # Gap
        # Second streak: Jan 10-15 (6 days)
        dates = [
            date(2024, 1, 1),
            date(2024, 1, 2),
            date(2024, 1, 3),
            date(2024, 1, 10),
            date(2024, 1, 11),
            date(2024, 1, 12),
            date(2024, 1, 13),
            date(2024, 1, 14),
            date(2024, 1, 15),
        ]
        result = calculate_streaks(dates)
        assert result.longest_streak == 6
        assert result.longest_streak_start == date(2024, 1, 10)
        assert result.longest_streak_end == date(2024, 1, 15)

    def test_duplicate_dates_counted_twice(self):
        dates = [
            date(2024, 1, 1),
            date(2024, 1, 1),  # duplicate
            date(2024, 1, 2),
        ]
        result = calculate_streaks(dates)
        assert result.total_commits == 3
        assert result.longest_streak == 2  # unique dates: Jan 1, Jan 2

    def test_single_day_multiple_commits(self):
        d = date(2024, 1, 15)
        dates = [d, d, d, d]
        result = calculate_streaks(dates)
        assert result.total_commits == 4
        assert result.current_streak == 1
        assert result.longest_streak == 1

    def test_current_streak_today(self):
        today = date.today()
        dates = [today, today - timedelta(days=1), today - timedelta(days=2)]
        result = calculate_streaks(dates)
        assert result.current_streak == 3
        assert result.current_streak_start == today

    def test_current_streak_yesterday(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        dates = [yesterday, yesterday - timedelta(days=1), yesterday - timedelta(days=2)]
        result = calculate_streaks(dates)
        assert result.current_streak == 3
        assert result.current_streak_start == yesterday

    def test_current_streak_gap(self):
        today = date.today()
        dates = [
            today,
            today - timedelta(days=1),
            # gap
            today - timedelta(days=3),
        ]
        result = calculate_streaks(dates)
        assert result.current_streak == 2  # only today and yesterday

    def test_no_recent_commits(self):
        old_date = date.today() - timedelta(days=30)
        dates = [old_date, old_date - timedelta(days=1), old_date - timedelta(days=2)]
        result = calculate_streaks(dates)
        assert result.current_streak == 0

    def test_commits_today_count(self):
        today = date.today()
        dates = [today, today, today]
        result = calculate_streaks(dates)
        assert result.commits_today == 3


class TestCountByDate:
    """Test date counting helpers."""

    def test_count_specific_date(self):
        d = date(2024, 1, 15)
        dates = [d, d, date(2024, 1, 16), d]
        assert _count_by_date(dates, d) == 3


class TestCalculateLongestStreak:
    """Test longest streak calculation."""

    def test_empty(self):
        longest, start, end = _calculate_longest_streak(set())
        assert longest == 0
        assert start is None
        assert end is None

    def test_single_date(self):
        d = {date(2024, 1, 1)}
        longest, start, end = _calculate_longest_streak(d)
        assert longest == 1
        assert start == date(2024, 1, 1)
        assert end == date(2024, 1, 1)

    def test_non_consecutive(self):
        d = {
            date(2024, 1, 1),
            date(2024, 1, 5),
            date(2024, 1, 10),
        }
        longest, start, end = _calculate_longest_streak(d)
        assert longest == 1

    def test_full_year_consecutive(self):
        # Generate a full year of consecutive days
        d = set()
        start = date(2024, 1, 1)
        for i in range(365):
            d.add(start + timedelta(days=i))
        longest, lstart, lend = _calculate_longest_streak(d)
        assert longest == 365
        assert lstart == start
        assert lend == start + timedelta(days=364)


class TestCalculateCurrentStreak:
    """Test current streak calculation."""

    def test_empty(self):
        today = date.today()
        streak, start = _calculate_current_streak(set(), today)
        assert streak == 0
        assert start is None

    def test_only_today(self):
        today = date.today()
        streak, start = _calculate_current_streak({today}, today)
        assert streak == 1
        assert start == today

    def test_yesterday_and_before(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        two_days_ago = today - timedelta(days=2)
        streak, start = _calculate_current_streak(
            {yesterday, two_days_ago}, today
        )
        assert streak == 2
        assert start == yesterday

    def test_today_and_yesterday(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        streak, start = _calculate_current_streak({today, yesterday}, today)
        assert streak == 2
        assert start == today
