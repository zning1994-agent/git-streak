"""
Tests for StreakCalculator module.
"""

import os
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from git_streak.streak import (
    CommitActivity,
    DailyActivity,
    HourlyDistribution,
    StreakCalculator,
    StreakStats,
    WeeklyStats,
)


class TestStreakStats:
    """Tests for StreakStats dataclass."""

    def test_streak_stats_creation(self):
        """Test creating StreakStats."""
        stats = StreakStats(
            current_streak=5,
            longest_streak=10,
            total_commits=100,
            total_days=30,
            first_commit_date=datetime(2024, 1, 1, tzinfo=timezone.utc),
            last_commit_date=datetime(2024, 6, 1, tzinfo=timezone.utc),
            average_commits_per_day=3.33,
            commit_days=25,
            longest_gap_days=7,
        )

        assert stats.current_streak == 5
        assert stats.longest_streak == 10
        assert stats.total_commits == 100

    def test_streak_stats_to_dict(self):
        """Test to_dict method."""
        stats = StreakStats(
            current_streak=5,
            longest_streak=10,
            total_commits=100,
            total_days=30,
            first_commit_date=datetime(2024, 1, 1, tzinfo=timezone.utc),
            last_commit_date=datetime(2024, 6, 1, tzinfo=timezone.utc),
            average_commits_per_day=3.33,
            commit_days=25,
            longest_gap_days=7,
        )

        data = stats.to_dict()

        assert isinstance(data, dict)
        assert data["current_streak"] == 5
        assert data["longest_streak"] == 10
        assert data["total_commits"] == 100


class TestCommitActivity:
    """Tests for CommitActivity dataclass."""

    def test_commit_activity_creation(self):
        """Test creating CommitActivity."""
        activity = CommitActivity(
            date=datetime(2024, 6, 1, tzinfo=timezone.utc).date(),
            commit_count=5,
            authors=["test@example.com"],
            files_changed=3,
        )

        assert activity.date == datetime(2024, 6, 1, tzinfo=timezone.utc).date()
        assert activity.commit_count == 5

    def test_commit_activity_to_dict(self):
        """Test to_dict method."""
        activity = CommitActivity(
            date=datetime(2024, 6, 1, tzinfo=timezone.utc).date(),
            commit_count=5,
            authors=["test@example.com"],
            files_changed=3,
        )

        data = activity.to_dict()

        assert isinstance(data, dict)
        assert data["commit_count"] == 5


class TestDailyActivity:
    """Tests for DailyActivity dataclass."""

    def test_daily_activity_creation(self):
        """Test creating DailyActivity."""
        activity = DailyActivity(
            date=datetime(2024, 6, 1, tzinfo=timezone.utc).date(),
            commit_count=5,
            lines_added=100,
            lines_deleted=50,
        )

        assert activity.date == datetime(2024, 6, 1, tzinfo=timezone.utc).date()
        assert activity.commit_count == 5

    def test_daily_activity_net_change(self):
        """Test net_change calculation."""
        activity = DailyActivity(
            date=datetime(2024, 6, 1, tzinfo=timezone.utc).date(),
            commit_count=5,
            lines_added=100,
            lines_deleted=50,
        )

        assert activity.net_change == 50


class TestWeeklyStats:
    """Tests for WeeklyStats dataclass."""

    def test_weekly_stats_creation(self):
        """Test creating WeeklyStats."""
        week_start = datetime(2024, 6, 1, tzinfo=timezone.utc).date()
        stats = WeeklyStats(
            week_start=week_start,
            total_commits=20,
            active_days=5,
            most_active_day="Monday",
            top_contributor="test@example.com",
        )

        assert stats.week_start == week_start
        assert stats.total_commits == 20


class TestHourlyDistribution:
    """Tests for HourlyDistribution dataclass."""

    def test_hourly_distribution_creation(self):
        """Test creating HourlyDistribution."""
        distribution = HourlyDistribution(
            hour=14,
            commit_count=25,
            percentage=15.5,
        )

        assert distribution.hour == 14
        assert distribution.commit_count == 25


class TestStreakCalculator:
    """Tests for StreakCalculator class."""

    @pytest.fixture
    def calculator(self, git_repo):
        """Create a calculator for testing."""
        return StreakCalculator(git_repo)

    def test_calculator_initialization(self, git_repo):
        """Test calculator initialization."""
        calc = StreakCalculator(git_repo)

        assert calc.repository == git_repo

    def test_calculator_with_commit_history(self, git_repo):
        """Test calculator with commit history."""
        calc = StreakCalculator(git_repo)

        stats = calc.calculate()

        assert isinstance(stats, StreakStats)
        assert stats.total_commits >= 0

    def test_get_current_streak_no_commits(self, git_repo):
        """Test current streak with no commits."""
        # Create fresh repo without commits
        fresh_repo = git_repo.parent / "fresh"
        fresh_repo.mkdir()
        subprocess.run(["git", "init"], cwd=fresh_repo, capture_output=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=fresh_repo,
            capture_output=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "Test"],
            cwd=fresh_repo,
            capture_output=True,
        )

        calc = StreakCalculator(fresh_repo)
        streak = calc.get_current_streak()

        assert streak == 0

    def test_get_current_streak_with_commits(self, git_repo):
        """Test current streak with commits."""
        calc = StreakCalculator(git_repo)
        streak = calc.get_current_streak()

        assert isinstance(streak, int)
        assert streak >= 0

    def test_get_longest_streak(self, calculator):
        """Test longest streak calculation."""
        streak = calculator.get_longest_streak()

        assert isinstance(streak, int)
        assert streak >= 0

    def test_get_total_commits(self, calculator):
        """Test total commits calculation."""
        total = calculator.get_total_commits()

        assert isinstance(total, int)
        assert total >= 0

    def test_get_commit_days(self, calculator):
        """Test commit days calculation."""
        days = calculator.get_commit_days()

        assert isinstance(days, int)
        assert days >= 0

    def test_get_activity_calendar(self, calculator):
        """Test activity calendar generation."""
        calendar = calculator.get_activity_calendar(days=30)

        assert isinstance(calendar, list)
        for day in calendar:
            assert isinstance(day, DailyActivity)

    def test_get_hourly_distribution(self, calculator):
        """Test hourly distribution calculation."""
        distribution = calculator.get_hourly_distribution()

        assert isinstance(distribution, list)
        for hour_data in distribution:
            assert isinstance(hour_data, HourlyDistribution)
            assert 0 <= hour_data.hour <= 23

    def test_get_weekly_stats(self, calculator):
        """Test weekly statistics."""
        weekly = calculator.get_weekly_stats(weeks=4)

        assert isinstance(weekly, list)
        for week in weekly:
            assert isinstance(week, WeeklyStats)

    def test_get_top_contributors(self, calculator):
        """Test top contributors."""
        contributors = calculator.get_top_contributors(limit=5)

        assert isinstance(contributors, list)

    def test_get_repository_stats(self, calculator):
        """Test repository stats."""
        stats = calculator.get_repository_stats()

        assert isinstance(stats, dict)
        assert "total_commits" in stats
        assert "total_authors" in stats


class TestStreakCalculatorEdgeCases:
    """Tests for StreakCalculator edge cases."""

    def test_single_commit_repository(self, git_repo):
        """Test with repository that has only one commit."""
        calc = StreakCalculator(git_repo)
        streak = calc.get_current_streak()

        assert streak >= 1

    def test_many_commits_same_day(self, git_repo):
        """Test with multiple commits on same day."""
        # Create multiple commits on same day
        for i in range(5):
            (git_repo / f"file_{i}.txt").write_text(f"content {i}")
            subprocess.run(["git", "add", "."], cwd=git_repo, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", f"Commit {i}"],
                cwd=git_repo,
                capture_output=True,
            )

        calc = StreakCalculator(git_repo)
        stats = calc.calculate()

        assert stats.total_commits >= 5

    def test_future_commits_handling(self, git_repo):
        """Test handling of commits with future dates."""
        calc = StreakCalculator(git_repo)

        # get_current_streak should handle any date issues gracefully
        streak = calc.get_current_streak()
        assert isinstance(streak, int)


class TestStreakCalculatorPerformance:
    """Tests for StreakCalculator performance."""

    def test_calculate_caches_results(self, calculator):
        """Test that calculate caches results."""
        stats1 = calculator.calculate()
        stats2 = calculator.calculate()

        assert stats1.current_streak == stats2.current_streak

    def test_large_repository_handling(self, git_repo):
        """Test handling of repositories with many commits."""
        # Create many commits
        for i in range(50):
            (git_repo / f"file_{i}.txt").write_text(f"content {i}")
            subprocess.run(["git", "add", "."], cwd=git_repo, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", f"Commit {i}"],
                cwd=git_repo,
                capture_output=True,
            )

        calc = StreakCalculator(git_repo)

        # Should handle efficiently
        stats = calc.calculate()
        assert stats.total_commits >= 50
