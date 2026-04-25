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
