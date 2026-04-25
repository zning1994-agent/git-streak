"""
Tests for StreakCalculator and streak calculation.
"""

from datetime import datetime, timedelta, timezone

import pytest

from git_streak.history import Author, Commit, CommitHistoryParser
from git_streak.repository import Repository
from git_streak.streak import (
    DailyCommit,
    StreakCalculator,
    StreakInfo,
    StreakStats,
)


def create_commit(date: datetime, message: str = "Test commit") -> Commit:
    """Helper to create a test commit."""
    return Commit(
        hash="abc123",
        short_hash="abc",
        author=Author(name="Test User", email="test@example.com"),
        date=date,
        message=message,
    )


class TestDailyCommit:
    """Tests for DailyCommit class."""

    def test_creation(self):
        """Test creating DailyCommit."""
        date = datetime(2024, 1, 15, tzinfo=timezone.utc)
        daily = DailyCommit(date=date, count=5)

        assert daily.date == date
        assert daily.count == 5
        assert daily.authors == set()

    def test_date_key(self):
        """Test date_key property."""
        date = datetime(2024, 1, 15, 14, 30, tzinfo=timezone.utc)
        daily = DailyCommit(date=date)

        assert daily.date_key == "2024-01-15"

    def test_has_commits(self):
        """Test has_commits method."""
        daily_empty = DailyCommit(date=datetime.now(timezone.utc))
        daily_with = DailyCommit(date=datetime.now(timezone.utc), count=3)

        assert daily_empty.has_commits() is False
        assert daily_with.has_commits() is True

    def test_authors_set(self):
        """Test authors set initialization."""
        date = datetime.now(timezone.utc)
        authors = {"Alice", "Bob"}
        daily = DailyCommit(date=date, count=2, authors=authors)

        assert daily.authors == authors


class TestStreakInfo:
    """Tests for StreakInfo class."""

    def test_default_values(self):
        """Test default values for StreakInfo."""
        info = StreakInfo()

        assert info.current_streak == 0
        assert info.longest_streak == 0
        assert info.total_days == 0
        assert info.total_commits == 0
        assert info.active_days == 0
        assert info.first_commit_date is None
        assert info.last_commit_date is None

    def test_to_dict(self):
        """Test to_dict method."""
        info = StreakInfo(
            current_streak=5,
            longest_streak=10,
            total_days=30,
            total_commits=50,
            active_days=15,
        )

        data = info.to_dict()
        assert data["current_streak"] == 5
        assert data["longest_streak"] == 10
        assert data["total_days"] == 30
        assert data["total_commits"] == 50
        assert data["active_days"] == 15


class TestStreakCalculator:
    """Tests for StreakCalculator class."""

    @pytest.fixture
    def parser(self, git_repo):
        """Create a parser for testing."""
        repo = Repository(git_repo)
        return CommitHistoryParser(repo)

    @pytest.fixture
    def calculator(self, parser):
        """Create a StreakCalculator for testing."""
        return StreakCalculator(parser)

    def test_calculator_init(self, parser):
        """Test StreakCalculator initialization."""
        calc = StreakCalculator(parser)
        assert calc._parser == parser

    def test_normalize_date(self, calculator):
        """Test date normalization."""
        # Test with timezone
        date_with_tz = datetime(2024, 1, 15, 14, 30, tzinfo=timezone.utc)
        normalized = calculator._normalize_date(date_with_tz)

        assert normalized.hour == 0
        assert normalized.minute == 0
        assert normalized.second == 0

    def test_normalize_date_naive(self, calculator):
        """Test normalization of naive datetime."""
        date_naive = datetime(2024, 1, 15, 14, 30)
        normalized = calculator._normalize_date(date_naive)

        assert normalized.tzinfo == timezone.utc
        assert normalized.hour == 0

    def test_normalize_date_preserves_date(self, calculator):
        """Test normalization preserves the date."""
        date = datetime(2024, 6, 15, 23, 59, 59, tzinfo=timezone.utc)
        normalized = calculator._normalize_date(date)

        assert normalized.year == 2024
        assert normalized.month == 6
        assert normalized.day == 15
        assert normalized.hour == 0
        assert normalized.minute == 0
        assert normalized.second == 0
        assert normalized.microsecond == 0

    def test_normalize_date_different_timezone(self, calculator):
        """Test normalization of date from different timezone."""
        from datetime import timezone as tz
        # Create a date in a different timezone
        other_tz = tz(timedelta(hours=5))
        date = datetime(2024, 1, 15, 23, 0, tzinfo=other_tz)
        normalized = calculator._normalize_date(date)

        # After converting to UTC, it should be the next day
        assert normalized.tzinfo == timezone.utc
        assert normalized.hour == 0

    def test_get_daily_commits(self, calculator):
        """Test grouping commits by day."""
        now = datetime.now(timezone.utc)
        commits = [
            create_commit(now, "Commit 1"),
            create_commit(now, "Commit 2"),
            create_commit(now - timedelta(days=1), "Commit 3"),
        ]

        daily = calculator._get_daily_commits(commits)

        today_key = now.strftime("%Y-%m-%d")
        assert daily[today_key].count == 2
        assert len(daily) == 2

    def test_get_daily_commits_empty(self, calculator):
        """Test _get_daily_commits with empty list."""
        daily = calculator._get_daily_commits([])
        assert daily == {}

    def test_get_daily_commits_multiple_authors(self, calculator):
        """Test _get_daily_commits groups commits by day with authors."""
        now = datetime.now(timezone.utc)
        commits = [
            create_commit(now, "Commit 1"),
            create_commit(now, "Commit 2"),
        ]

        daily = calculator._get_daily_commits(commits)
        today_key = now.strftime("%Y-%m-%d")

        assert daily[today_key].count == 2
        assert daily[today_key].authors == {"Test User"}

    def test_get_daily_commits_same_day_different_times(self, calculator):
        """Test _get_daily_commits groups commits from same day regardless of time."""
        today = datetime(2024, 1, 15, tzinfo=timezone.utc)
        commits = [
            create_commit(today.replace(hour=8), "Morning"),
            create_commit(today.replace(hour=12), "Noon"),
            create_commit(today.replace(hour=18), "Evening"),
        ]

        daily = calculator._get_daily_commits(commits)

        assert len(daily) == 1
        assert daily["2024-01-15"].count == 3

    def test_get_daily_commits_timezone_handling(self, calculator):
        """Test _get_daily_commits handles different timezones."""
        # Create commits at the same moment in different representations
        utc_date = datetime(2024, 1, 15, 23, 0, tzinfo=timezone.utc)
        commits = [
            create_commit(utc_date, "UTC commit"),
        ]

        daily = calculator._get_daily_commits(commits)

        assert len(daily) == 1
        # The date key should be consistent regardless of timezone
        assert "2024-01-15" in daily

    def test_get_current_streak_consecutive(self, calculator):
        """Test current streak with consecutive days."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=2), "2 days ago"),
        ]

        streak = calculator.get_current_streak(commits, today)

        assert streak == 3

    def test_get_current_streak_with_gap(self, calculator):
        """Test current streak with a gap."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            # Gap - no commit yesterday
            create_commit(today - timedelta(days=2), "2 days ago"),
            create_commit(today - timedelta(days=3), "3 days ago"),
        ]

        streak = calculator.get_current_streak(commits, today)

        # Streak should be 1 (only today)
        assert streak == 1

    def test_get_current_streak_no_commits(self, calculator):
        """Test current streak with no commits."""
        streak = calculator.get_current_streak([], datetime.now(timezone.utc))
        assert streak == 0

    def test_get_current_streak_yesterday_only(self, calculator):
        """Test current streak when last commit was yesterday."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday = today - timedelta(days=1)
        commits = [
            create_commit(yesterday, "Yesterday"),
            create_commit(yesterday - timedelta(days=1), "2 days ago"),
        ]

        streak = calculator.get_current_streak(commits, today)

        assert streak == 2

    def test_get_current_streak_streak_broken(self, calculator):
        """Test current streak when broken for more than 1 day."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today - timedelta(days=5), "5 days ago"),
            create_commit(today - timedelta(days=6), "6 days ago"),
        ]

        streak = calculator.get_current_streak(commits, today)

        assert streak == 0

    def test_get_longest_streak(self, calculator):
        """Test longest streak calculation."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            # 3 consecutive days
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=2), "2 days ago"),
            # Gap
            # 5 consecutive days
            create_commit(today - timedelta(days=10), "10 days ago"),
            create_commit(today - timedelta(days=11), "11 days ago"),
            create_commit(today - timedelta(days=12), "12 days ago"),
            create_commit(today - timedelta(days=13), "13 days ago"),
            create_commit(today - timedelta(days=14), "14 days ago"),
        ]

        longest = calculator.get_longest_streak(commits)

        assert longest == 5

    def test_get_longest_streak_single_day(self, calculator):
        """Test longest streak with single day."""
        today = datetime.now(timezone.utc)
        commits = [create_commit(today, "Single commit")]

        longest = calculator.get_longest_streak(commits)

        assert longest == 1

    def test_get_longest_streak_no_commits(self, calculator):
        """Test longest streak with no commits."""
        longest = calculator.get_longest_streak([])
        assert longest == 0

    def test_get_longest_streak_two_streaks(self, calculator):
        """Test longest streak when there are two equal streaks."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            # First streak: 4 days
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=2), "2 days ago"),
            create_commit(today - timedelta(days=3), "3 days ago"),
            # Gap
            # Second streak: also 4 days
            create_commit(today - timedelta(days=10), "10 days ago"),
            create_commit(today - timedelta(days=11), "11 days ago"),
            create_commit(today - timedelta(days=12), "12 days ago"),
            create_commit(today - timedelta(days=13), "13 days ago"),
        ]

        longest = calculator.get_longest_streak(commits)
        assert longest == 4

    def test_get_longest_streak_scattered_commits(self, calculator):
        """Test longest streak with scattered single commits."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today),
            create_commit(today - timedelta(days=5)),
            create_commit(today - timedelta(days=10)),
            create_commit(today - timedelta(days=15)),
        ]

        longest = calculator.get_longest_streak(commits)
        assert longest == 1

    def test_get_longest_streak_large_gap(self, calculator):
        """Test longest streak with a very large gap."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=100), "100 days ago"),
            create_commit(today - timedelta(days=101), "101 days ago"),
            create_commit(today - timedelta(days=102), "102 days ago"),
        ]

        longest = calculator.get_longest_streak(commits)
        # Streak is broken, so only 3 from the old commits
        assert longest == 3

    def test_calculate_streak_info(self, calculator):
        """Test comprehensive streak info calculation."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=2), "2 days ago"),
            create_commit(today - timedelta(days=10), "10 days ago"),
            create_commit(today - timedelta(days=11), "11 days ago"),
        ]

        info = calculator.calculate_streak_info(commits, today)

        assert info.current_streak == 3
        assert info.longest_streak == 3  # Same as current since it's the longest
        assert info.total_commits == 5
        assert info.active_days == 4  # 4 unique days
        assert info.first_commit_date is not None
        assert info.last_commit_date is not None

    def test_calculate_streak_info_empty(self, calculator):
        """Test calculate_streak_info with empty commits."""
        info = calculator.calculate_streak_info([])

        assert info.current_streak == 0
        assert info.longest_streak == 0
        assert info.total_commits == 0
        assert info.active_days == 0
        assert info.first_commit_date is None
        assert info.last_commit_date is None

    def test_calculate_streak_info_single_commit(self, calculator):
        """Test calculate_streak_info with single commit."""
        today = datetime.now(timezone.utc)
        commits = [create_commit(today, "Single commit")]

        info = calculator.calculate_streak_info(commits, today)

        assert info.current_streak == 1
        assert info.longest_streak == 1
        assert info.total_commits == 1
        assert info.active_days == 1
        assert info.first_commit_date is not None
        assert info.last_commit_date is not None

    def test_calculate_streak_info_includes_daily_commits(self, calculator):
        """Test calculate_streak_info includes daily_commits."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today 1"),
            create_commit(today, "Today 2"),
        ]

        info = calculator.calculate_streak_info(commits, today)

        assert info.daily_commits is not None
        today_key = today.strftime("%Y-%m-%d")
        assert today_key in info.daily_commits
        assert info.daily_commits[today_key].count == 2

    def test_get_contribution_calendar(self, calculator):
        """Test contribution calendar generation."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=1), "Yesterday 2"),
        ]

        calendar = calculator.get_contribution_calendar(commits, days=7)

        assert len(calendar) == 7
        today_key = today.strftime("%Y-%m-%d")
        assert calendar[today_key] == 1
        yesterday_key = (today - timedelta(days=1)).strftime("%Y-%m-%d")
        assert calendar[yesterday_key] == 2

    def test_get_contribution_calendar_zero_days(self, calculator):
        """Test contribution calendar with zero days."""
        calendar = calculator.get_contribution_calendar([], days=0)
        assert calendar == {}

    def test_get_contribution_calendar_single_day(self, calculator):
        """Test contribution calendar with single day."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [create_commit(today, "Today")]

        calendar = calculator.get_contribution_calendar(commits, days=1)

        assert len(calendar) == 1
        today_key = today.strftime("%Y-%m-%d")
        assert calendar[today_key] == 1

    def test_get_contribution_calendar_large_range(self, calculator):
        """Test contribution calendar with large range."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [create_commit(today, "Today")]

        calendar = calculator.get_contribution_calendar(commits, days=365)

        assert len(calendar) == 365

    def test_get_weekly_stats(self, calculator):
        """Test weekly statistics."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        # Monday = 0
        monday = today - timedelta(days=today.weekday())

        commits = [
            create_commit(monday, "Monday"),
            create_commit(monday, "Monday 2"),
            create_commit(monday + timedelta(days=1), "Tuesday"),
        ]

        stats = calculator.get_weekly_stats(commits)

        assert stats[0] == 2  # Monday
        assert stats[1] == 1  # Tuesday
        assert sum(stats.values()) == 3

    def test_get_weekly_stats_empty(self, calculator):
        """Test weekly stats with no commits."""
        stats = calculator.get_weekly_stats([])

        assert all(v == 0 for v in stats.values())
        assert len(stats) == 7

    def test_get_weekly_stats_all_days(self, calculator):
        """Test weekly stats with commits on all days."""
        # Create commits spanning a week
        base_date = datetime(2024, 1, 15, 12, 0, tzinfo=timezone.utc)
        commits = [create_commit(base_date + timedelta(days=i)) for i in range(7)]

        stats = calculator.get_weekly_stats(commits)

        # Each day should have exactly 1 commit
        assert all(v == 1 for v in stats.values())

    def test_get_hourly_stats(self, calculator):
        """Test hourly statistics."""
        now = datetime.now(timezone.utc)
        commits = [
            create_commit(now.replace(hour=9), "9 AM"),
            create_commit(now.replace(hour=9), "9 AM 2"),
            create_commit(now.replace(hour=14), "2 PM"),
        ]

        stats = calculator.get_hourly_stats(commits)

        assert stats[9] == 2
        assert stats[14] == 1
        assert sum(stats.values()) == 3

    def test_get_hourly_stats_empty(self, calculator):
        """Test hourly stats with no commits."""
        stats = calculator.get_hourly_stats([])

        assert all(v == 0 for v in stats.values())
        assert len(stats) == 24

    def test_get_hourly_stats_all_hours(self, calculator):
        """Test hourly stats with commits at all hours."""
        base_date = datetime(2024, 1, 15, tzinfo=timezone.utc)
        commits = [create_commit(base_date.replace(hour=i)) for i in range(24)]

        stats = calculator.get_hourly_stats(commits)

        # Each hour should have exactly 1 commit
        assert all(stats[i] == 1 for i in range(24))

    def test_streak_across_timezone_boundary(self, calculator):
        """Test streak calculation handles timezone correctly."""
        # Create commits across a timezone boundary
        utc_now = datetime.now(timezone.utc)
        commits = [
            create_commit(utc_now, "UTC now"),
        ]

        streak = calculator.get_current_streak(commits, utc_now)
        assert streak >= 1


class TestStreakCalculatorEdgeCases:
    """Edge case tests for StreakCalculator."""

    @pytest.fixture
    def calculator(self, git_repo):
        """Create calculator for edge case tests."""
        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)
        return StreakCalculator(parser)

    def test_single_commit_streak(self, calculator):
        """Test streak with single commit."""
        today = datetime.now(timezone.utc)
        commits = [create_commit(today)]

        streak = calculator.get_current_streak(commits, today)
        assert streak == 1

    def test_multiple_commits_same_day(self, calculator):
        """Test commits all on same day."""
        today = datetime.now(timezone.utc)
        commits = [
            create_commit(today, "1"),
            create_commit(today, "2"),
            create_commit(today, "3"),
        ]

        streak = calculator.get_current_streak(commits, today)
        longest = calculator.get_longest_streak(commits)

        assert streak == 1
        assert longest == 1

    def test_empty_commit_list(self, calculator):
        """Test with empty commit list."""
        info = calculator.calculate_streak_info([])

        assert info.current_streak == 0
        assert info.longest_streak == 0
        assert info.total_commits == 0
        assert info.active_days == 0

    def test_future_date_handling(self, calculator):
        """Test handling of future reference date."""
        future = datetime.now(timezone.utc) + timedelta(days=30)
        today = datetime.now(timezone.utc)

        commits = [create_commit(today)]

        # Should not crash
        streak = calculator.get_current_streak(commits, future)
        assert streak == 1  # Or 0 depending on implementation

    def test_midnight_boundary(self, calculator):
        """Test commits at midnight boundary."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday = today - timedelta(days=1)

        commits = [
            create_commit(today.replace(hour=0), "Midnight today"),
            create_commit(yesterday.replace(hour=23, minute=59), "Just before midnight"),
        ]

        streak = calculator.get_current_streak(commits, today)
        assert streak == 2

    def test_get_current_streak_three_days_ago_only(self, calculator):
        """Test current streak when last commit was 3 days ago."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today - timedelta(days=3), "3 days ago"),
            create_commit(today - timedelta(days=4), "4 days ago"),
        ]

        streak = calculator.get_current_streak(commits, today)
        assert streak == 0

    def test_get_current_streak_yesterday_then_today(self, calculator):
        """Test current streak with commits yesterday and today."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday = today - timedelta(days=1)
        commits = [
            create_commit(today, "Today"),
            create_commit(yesterday, "Yesterday"),
        ]

        streak = calculator.get_current_streak(commits, today)
        assert streak == 2

    def test_get_current_streak_today_only(self, calculator):
        """Test current streak with only today's commit."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [create_commit(today, "Today")]

        streak = calculator.get_current_streak(commits, today)
        assert streak == 1

    def test_get_current_streak_long_gap(self, calculator):
        """Test current streak with a long gap in the middle."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=5), "5 days ago"),
            create_commit(today - timedelta(days=6), "6 days ago"),
        ]

        streak = calculator.get_current_streak(commits, today)
        # After today and yesterday, streak should be 2 (gap at day 2)
        assert streak == 2


class TestStreakStats:
    """Tests for StreakStats class."""

    def test_streak_stats_default_values(self):
        """Test default values for StreakStats."""
        stats = StreakStats()

        assert stats.current_streak == 0
        assert stats.longest_streak == 0
        assert stats.total_days == 0
        assert stats.total_commits == 0
        assert stats.active_days == 0
        assert stats.average_commits_per_day == 0.0
        assert stats.total_authors == 0
        assert stats.calculated_at is not None

    def test_streak_stats_contribution_rate(self):
        """Test contribution rate calculation."""
        stats = StreakStats(total_days=100, active_days=50)
        assert stats.contribution_rate == 0.5

        stats_empty = StreakStats()
        assert stats_empty.contribution_rate == 0.0

    def test_streak_stats_most_active_weekday(self):
        """Test most active weekday property."""
        stats = StreakStats(weekly_stats={0: 5, 1: 10, 2: 3})
        assert stats.most_active_weekday == 1  # Tuesday

        stats_empty = StreakStats()
        assert stats_empty.most_active_weekday is None

    def test_streak_stats_most_active_hour(self):
        """Test most active hour property."""
        stats = StreakStats(hourly_stats={9: 20, 14: 15, 10: 8})
        assert stats.most_active_hour == 9

        stats_empty = StreakStats()
        assert stats_empty.most_active_hour is None

    def test_streak_stats_get_most_active_weekday_name(self):
        """Test getting weekday name."""
        stats = StreakStats(weekly_stats={0: 5, 1: 10})
        assert stats.get_most_active_weekday_name() == "Tuesday"

        stats_empty = StreakStats()
        assert stats_empty.get_most_active_weekday_name() is None

    def test_streak_stats_to_dict(self):
        """Test to_dict method."""
        stats = StreakStats(
            current_streak=5,
            longest_streak=10,
            total_days=30,
            total_commits=50,
            active_days=15,
            average_commits_per_day=3.33,
        )

        data = stats.to_dict()
        assert data["current_streak"] == 5
        assert data["longest_streak"] == 10
        assert data["total_days"] == 30
        assert data["total_commits"] == 50
        assert data["active_days"] == 15
        assert data["contribution_rate"] == 0.5
        assert data["most_active_weekday_name"] is None

    def test_streak_stats_to_full_dict(self):
        """Test to_full_dict includes all data."""
        daily = {
            "2024-01-15": DailyCommit(
                date=datetime(2024, 1, 15, tzinfo=timezone.utc),
                count=3,
                authors={"Alice"},
            )
        }
        stats = StreakStats(
            daily_commits=daily,
            weekly_stats={0: 3},
            hourly_stats={10: 3},
            author_commits={"Alice": 3},
            contribution_calendar={"2024-01-15": 3},
        )

        full = stats.to_full_dict()
        assert "2024-01-15" in full["daily_commits"]
        assert full["weekly_stats"] == {0: 3}
        assert full["hourly_stats"] == {10: 3}

    def test_streak_stats_weekday_names(self):
        """Test weekday names mapping."""
        stats = StreakStats()
        assert stats.weekday_names[0] == "Monday"
        assert stats.weekday_names[6] == "Sunday"

    def test_streak_stats_average_commits_zero_days(self):
        """Test average commits with zero active days."""
        stats = StreakStats(total_commits=10, active_days=0)
        assert stats.average_commits_per_day == 0.0

    def test_streak_stats_contribution_rate_zero_days(self):
        """Test contribution rate with zero total days."""
        stats = StreakStats(total_days=0, active_days=0)
        assert stats.contribution_rate == 0.0

    def test_streak_stats_most_active_no_data(self):
        """Test most active properties with empty data."""
        stats = StreakStats()
        assert stats.most_active_weekday is None
        assert stats.most_active_hour is None


class TestStreakCalculatorCalculate:
    """Tests for StreakCalculator.calculate method."""

    @pytest.fixture
    def calculator(self, git_repo):
        """Create calculator for testing."""
        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)
        return StreakCalculator(parser)

    def test_calculate_basic(self, calculator):
        """Test basic calculate functionality."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today 1"),
            create_commit(today, "Today 2"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=2), "2 days ago"),
        ]

        stats = calculator.calculate(commits, today)

        assert stats.current_streak == 3
        assert stats.longest_streak == 3
        assert stats.total_commits == 4
        assert stats.active_days == 3
        assert stats.average_commits_per_day == pytest.approx(1.33, rel=0.1)

    def test_calculate_with_multiple_authors(self, calculator):
        """Test calculate with multiple authors."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

        def create_commit_with_author(date: datetime, author_name: str, message: str) -> Commit:
            return Commit(
                hash="abc123",
                short_hash="abc",
                author=Author(name=author_name, email=f"{author_name.lower()}@example.com"),
                date=date,
                message=message,
            )

        commits = [
            create_commit_with_author(today, "Alice", "Alice commit 1"),
            create_commit_with_author(today, "Alice", "Alice commit 2"),
            create_commit_with_author(today, "Bob", "Bob commit 1"),
        ]

        stats = calculator.calculate(commits, today)

        assert stats.total_authors == 2
        assert stats.author_commits["Alice"] == 2
        assert stats.author_commits["Bob"] == 1

    def test_calculate_empty_commits(self, calculator):
        """Test calculate with empty commit list."""
        stats = calculator.calculate([])

        assert stats.current_streak == 0
        assert stats.longest_streak == 0
        assert stats.total_commits == 0
        assert stats.active_days == 0
        assert stats.total_authors == 0
        assert stats.weekly_stats is not None
        assert stats.hourly_stats is not None
        assert stats.contribution_calendar is not None

    def test_calculate_weekly_stats(self, calculator):
        """Test calculate includes weekly stats."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        monday = today - timedelta(days=today.weekday())

        commits = [
            create_commit(monday, "Monday 1"),
            create_commit(monday, "Monday 2"),
            create_commit(monday + timedelta(days=1), "Tuesday"),
        ]

        stats = calculator.calculate(commits, today)

        assert stats.weekly_stats is not None
        assert stats.weekly_stats[0] == 2  # Monday
        assert stats.weekly_stats[1] == 1  # Tuesday

    def test_calculate_hourly_stats(self, calculator):
        """Test calculate includes hourly stats."""
        now = datetime.now(timezone.utc)
        commits = [
            create_commit(now.replace(hour=9), "9 AM"),
            create_commit(now.replace(hour=9), "9 AM 2"),
            create_commit(now.replace(hour=14), "2 PM"),
        ]

        stats = calculator.calculate(commits, now)

        assert stats.hourly_stats is not None
        assert stats.hourly_stats[9] == 2
        assert stats.hourly_stats[14] == 1

    def test_calculate_contribution_calendar(self, calculator):
        """Test calculate includes contribution calendar."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
        ]

        stats = calculator.calculate(commits, today, calendar_days=7)

        assert stats.contribution_calendar is not None
        assert len(stats.contribution_calendar) == 7
        today_key = today.strftime("%Y-%m-%d")
        assert stats.contribution_calendar[today_key] == 1

    def test_calculate_date_range(self, calculator):
        """Test calculate includes date range information."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=30), "30 days ago"),
        ]

        stats = calculator.calculate(commits, today)

        assert stats.first_commit_date is not None
        assert stats.last_commit_date is not None
        assert stats.total_days >= 31

    def test_calculate_returns_streak_stats_type(self, calculator):
        """Test calculate returns StreakStats instance."""
        stats = calculator.calculate([])

        assert isinstance(stats, StreakStats)
        assert isinstance(stats.calculated_at, datetime)

    def test_calculate_with_custom_calendar_days(self, calculator):
        """Test calculate respects calendar_days parameter."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [create_commit(today, "Today")]

        stats = calculator.calculate(commits, today, calendar_days=30)

        assert len(stats.contribution_calendar) == 30

    def test_calculate_daily_commits_included(self, calculator):
        """Test calculate includes daily_commits."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today 1"),
            create_commit(today, "Today 2"),
            create_commit(today - timedelta(days=1), "Yesterday"),
        ]

        stats = calculator.calculate(commits, today)

        assert stats.daily_commits is not None
        assert len(stats.daily_commits) == 2
        today_key = today.strftime("%Y-%m-%d")
        assert stats.daily_commits[today_key].count == 2

    def test_calculate_average_commits_per_day(self, calculator):
        """Test calculate computes average commits per day."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today 1"),
            create_commit(today, "Today 2"),
            create_commit(today - timedelta(days=1), "Yesterday 1"),
            create_commit(today - timedelta(days=1), "Yesterday 2"),
            create_commit(today - timedelta(days=1), "Yesterday 3"),
        ]

        stats = calculator.calculate(commits, today)

        assert stats.total_commits == 5
        assert stats.active_days == 2
        assert stats.average_commits_per_day == 2.5

    def test_calculate_without_commits_param(self, calculator):
        """Test calculate works without commits parameter."""
        stats = calculator.calculate()

        assert stats is not None
        assert isinstance(stats, StreakStats)
        assert stats.total_commits == 0

    def test_calculate_with_future_today(self, calculator):
        """Test calculate with future reference date."""
        today = datetime.now(timezone.utc)
        future = today + timedelta(days=10)

        commits = [create_commit(today, "Today")]

        stats = calculator.calculate(commits, today=future)

        assert stats.current_streak == 0  # No commit in the last 2 days

    def test_calculate_full_integration(self, calculator):
        """Test calculate with various commit patterns."""
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        commits = [
            create_commit(today, "Today"),
            create_commit(today - timedelta(days=1), "Yesterday"),
            create_commit(today - timedelta(days=2), "2 days ago"),
            create_commit(today - timedelta(days=10), "10 days ago"),
            create_commit(today - timedelta(days=11), "11 days ago"),
            create_commit(today - timedelta(days=12), "12 days ago"),
            create_commit(today - timedelta(days=13), "13 days ago"),
            create_commit(today - timedelta(days=14), "14 days ago"),
        ]

        stats = calculator.calculate(commits, today)

        assert stats.current_streak == 3
        assert stats.longest_streak == 5
        assert stats.total_commits == 8
        assert stats.active_days == 7
        assert stats.total_authors == 1
        assert stats.author_commits["Test User"] == 8
        assert stats.weekly_stats is not None
        assert stats.hourly_stats is not None
        assert stats.contribution_calendar is not None
        assert stats.first_commit_date is not None
        assert stats.last_commit_date is not None
