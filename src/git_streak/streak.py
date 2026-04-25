"""
Streak calculation for git-streak.

This module provides streak calculation functionality to compute
GitHub-style contribution streaks from commit history.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from git_streak.history import Commit, CommitHistoryParser


@dataclass
class DailyCommit:
    """Represents commits for a single day."""

    date: datetime
    count: int = 0
    authors: set[str] | None = None

    def __post_init__(self) -> None:
        """Initialize authors set if not provided."""
        if self.authors is None:
            self.authors = set()

    @property
    def date_key(self) -> str:
        """Get date as string key (YYYY-MM-DD)."""
        return self.date.strftime("%Y-%m-%d")

    def has_commits(self) -> bool:
        """Check if there are any commits on this day."""
        return self.count > 0


@dataclass
class StreakInfo:
    """Information about a streak."""

    current_streak: int = 0
    longest_streak: int = 0
    total_days: int = 0
    total_commits: int = 0
    active_days: int = 0
    first_commit_date: datetime | None = None
    last_commit_date: datetime | None = None
    daily_commits: dict[str, DailyCommit] | None = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "current_streak": self.current_streak,
            "longest_streak": self.longest_streak,
            "total_days": self.total_days,
            "total_commits": self.total_commits,
            "active_days": self.active_days,
            "first_commit_date": self.first_commit_date.isoformat() if self.first_commit_date else None,
            "last_commit_date": self.last_commit_date.isoformat() if self.last_commit_date else None,
        }


@dataclass
class StreakStats:
    """
    Comprehensive statistics about a git repository's contribution streak.

    This class aggregates all streak-related statistics including
    current streak, longest streak, daily breakdown, and activity patterns.
    """

    # Core streak metrics
    current_streak: int = 0
    longest_streak: int = 0
    total_days: int = 0
    total_commits: int = 0
    active_days: int = 0
    average_commits_per_day: float = 0.0

    # Date information
    first_commit_date: datetime | None = None
    last_commit_date: datetime | None = None
    calculated_at: datetime | None = None

    # Daily breakdown
    daily_commits: dict[str, DailyCommit] | None = None

    # Activity patterns
    weekly_stats: dict[int, int] | None = None  # weekday -> count
    hourly_stats: dict[int, int] | None = None  # hour -> count

    # Author information
    total_authors: int = 0
    author_commits: dict[str, int] | None = None  # author -> count

    # Contribution calendar
    contribution_calendar: dict[str, int] | None = None  # date_key -> count

    def __post_init__(self) -> None:
        """Set calculated_at timestamp if not provided."""
        if self.calculated_at is None:
            self.calculated_at = datetime.now(timezone.utc)

    @property
    def contribution_rate(self) -> float:
        """Calculate the rate of active days to total days."""
        if self.total_days == 0:
            return 0.0
        return round(self.active_days / self.total_days, 2)

    @property
    def most_active_weekday(self) -> int | None:
        """Get the most active day of week (0=Monday, 6=Sunday)."""
        if not self.weekly_stats:
            return None
        if not self.weekly_stats or sum(self.weekly_stats.values()) == 0:
            return None
        return max(self.weekly_stats, key=self.weekly_stats.get)

    @property
    def most_active_hour(self) -> int | None:
        """Get the most active hour of day (0-23)."""
        if not self.hourly_stats:
            return None
        if not self.hourly_stats or sum(self.hourly_stats.values()) == 0:
            return None
        return max(self.hourly_stats, key=self.hourly_stats.get)

    @property
    def weekday_names(self) -> dict[int, str]:
        """Map weekday numbers to names."""
        return {
            0: "Monday",
            1: "Tuesday",
            2: "Wednesday",
            3: "Thursday",
            4: "Friday",
            5: "Saturday",
            6: "Sunday",
        }

    def get_most_active_weekday_name(self) -> str | None:
        """Get the name of the most active weekday."""
        day = self.most_active_weekday
        if day is None:
            return None
        return self.weekday_names.get(day)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "current_streak": self.current_streak,
            "longest_streak": self.longest_streak,
            "total_days": self.total_days,
            "total_commits": self.total_commits,
            "active_days": self.active_days,
            "average_commits_per_day": round(self.average_commits_per_day, 2),
            "first_commit_date": self.first_commit_date.isoformat() if self.first_commit_date else None,
            "last_commit_date": self.last_commit_date.isoformat() if self.last_commit_date else None,
            "calculated_at": self.calculated_at.isoformat() if self.calculated_at else None,
            "contribution_rate": self.contribution_rate,
            "most_active_weekday": self.most_active_weekday,
            "most_active_weekday_name": self.get_most_active_weekday_name(),
            "most_active_hour": self.most_active_hour,
            "total_authors": self.total_authors,
        }

    def to_full_dict(self) -> dict:
        """Convert to full dictionary including all statistics."""
        return {
            **self.to_dict(),
            "daily_commits": {
                date: {"count": dc.count, "authors": list(dc.authors)}
                for date, dc in (self.daily_commits or {}).items()
            },
            "weekly_stats": self.weekly_stats,
            "hourly_stats": self.hourly_stats,
            "author_commits": self.author_commits,
            "contribution_calendar": self.contribution_calendar,
        }


class StreakCalculator:
    """
    Calculator for GitHub-style contribution streaks.

    Calculates current streak, longest streak, and various statistics
    from commit history.
    """

    def __init__(self, parser: CommitHistoryParser):
        """
        Initialize the streak calculator.

        Args:
            parser: CommitHistoryParser instance with commit data.
        """
        self._parser = parser
        self._daily_commits: dict[str, DailyCommit] | None = None

    def _normalize_date(self, date: datetime) -> datetime:
        """
        Normalize date to UTC date without time component.

        Args:
            date: Date to normalize.

        Returns:
            Date normalized to UTC, date-only.
        """
        # Handle timezone-naive dates
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        else:
            date = date.astimezone(timezone.utc)

        return date.replace(hour=0, minute=0, second=0, microsecond=0)

    def _get_daily_commits(
        self,
        commits: list[Commit],
    ) -> dict[str, DailyCommit]:
        """
        Group commits by day.

        Args:
            commits: List of commits to group.

        Returns:
            Dictionary mapping date keys to DailyCommit objects.
        """
        daily: dict[str, DailyCommit] = {}

        for commit in commits:
            date_key = self._normalize_date(commit.date).strftime("%Y-%m-%d")

            if date_key not in daily:
                daily[date_key] = DailyCommit(
                    date=self._normalize_date(commit.date),
                    count=0,
                    authors=set(),
                )

            daily[date_key].count += 1
            daily[date_key].authors.add(commit.author.name)

        return daily

    def get_current_streak(
        self,
        commits: list[Commit] | None = None,
        today: datetime | None = None,
    ) -> int:
        """
        Calculate the current consecutive days streak.

        Counts backwards from today (or provided date) to find the
        longest consecutive sequence of days with at least one commit.

        Args:
            commits: List of commits to analyze. If None, fetches from parser.
            today: Reference date for calculation. Defaults to current date.

        Returns:
            Number of consecutive days in current streak.
        """
        if commits is None:
            commits = self._parser.parse_commits()

        daily_commits = self._get_daily_commits(commits)

        if not daily_commits:
            return 0

        # Determine the reference date
        if today is None:
            today = datetime.now(timezone.utc)
        today = self._normalize_date(today)

        # Build sorted list of dates with commits
        commit_dates = sorted(daily_commits.keys(), reverse=True)

        if not commit_dates:
            return 0

        # Get the most recent commit date
        most_recent = commit_dates[0]
        most_recent_date = datetime.strptime(most_recent, "%Y-%m-%d").replace(
            tzinfo=timezone.utc
        )

        # Check if the streak is broken (no commit today or yesterday)
        days_since_last = (today - most_recent_date).days

        # If last commit was more than 1 day ago, streak is 0
        if days_since_last > 1:
            return 0

        # Count consecutive days
        streak = 0
        current_date = most_recent_date if days_since_last == 0 else today - timedelta(days=1)

        while True:
            date_key = current_date.strftime("%Y-%m-%d")

            if date_key in daily_commits and daily_commits[date_key].count > 0:
                streak += 1
                current_date -= timedelta(days=1)
            else:
                break

        return streak

    def get_longest_streak(
        self,
        commits: list[Commit] | None = None,
    ) -> int:
        """
        Calculate the longest consecutive days streak.

        Args:
            commits: List of commits to analyze. If None, fetches from parser.

        Returns:
            Number of days in the longest streak.
        """
        if commits is None:
            commits = self._parser.parse_commits()

        daily_commits = self._get_daily_commits(commits)

        if not daily_commits:
            return 0

        # Get sorted dates
        sorted_dates = sorted(daily_commits.keys())

        if not sorted_dates:
            return 0

        longest = 1
        current = 1

        for i in range(1, len(sorted_dates)):
            prev_date = datetime.strptime(sorted_dates[i - 1], "%Y-%m-%d")
            curr_date = datetime.strptime(sorted_dates[i], "%Y-%m-%d")

            # Check if dates are consecutive
            if (curr_date - prev_date).days == 1:
                current += 1
                longest = max(longest, current)
            else:
                current = 1

        return longest

    def calculate_streak_info(
        self,
        commits: list[Commit] | None = None,
        today: datetime | None = None,
    ) -> StreakInfo:
        """
        Calculate comprehensive streak information.

        Args:
            commits: List of commits to analyze.
            today: Reference date for current streak calculation.

        Returns:
            StreakInfo with all calculated statistics.
        """
        if commits is None:
            commits = self._parser.parse_commits()

        daily_commits = self._get_daily_commits(commits)

        # Calculate date range
        if daily_commits:
            sorted_dates = sorted(daily_commits.keys())
            first_date = datetime.strptime(sorted_dates[0], "%Y-%m-%d").replace(
                tzinfo=timezone.utc
            )
            last_date = datetime.strptime(sorted_dates[-1], "%Y-%m-%d").replace(
                tzinfo=timezone.utc
            )

            # Calculate total days in range
            total_days = (last_date - first_date).days + 1
            active_days = len(daily_commits)
        else:
            first_date = None
            last_date = None
            total_days = 0
            active_days = 0

        # Calculate total commits
        total_commits = len(commits)

        return StreakInfo(
            current_streak=self.get_current_streak(commits, today),
            longest_streak=self.get_longest_streak(commits),
            total_days=total_days,
            total_commits=total_commits,
            active_days=active_days,
            first_commit_date=first_date,
            last_commit_date=last_date,
            daily_commits=daily_commits,
        )

    def calculate(
        self,
        commits: list[Commit] | None = None,
        today: datetime | None = None,
        calendar_days: int = 365,
    ) -> StreakStats:
        """
        Calculate comprehensive streak statistics.

        This is the main aggregation method that returns a complete
        StreakStats object with all available statistics.

        Args:
            commits: List of commits to analyze. If None, fetches from parser.
            today: Reference date for current streak calculation. Defaults to now.
            calendar_days: Number of days to include in contribution calendar.

        Returns:
            StreakStats with all calculated statistics.
        """
        if commits is None:
            commits = self._parser.parse_commits()

        daily_commits = self._get_daily_commits(commits)

        # Calculate date range
        if daily_commits:
            sorted_dates = sorted(daily_commits.keys())
            first_date = datetime.strptime(sorted_dates[0], "%Y-%m-%d").replace(
                tzinfo=timezone.utc
            )
            last_date = datetime.strptime(sorted_dates[-1], "%Y-%m-%d").replace(
                tzinfo=timezone.utc
            )
            total_days = (last_date - first_date).days + 1
            active_days = len(daily_commits)
        else:
            first_date = None
            last_date = None
            total_days = 0
            active_days = 0

        # Calculate total commits
        total_commits = len(commits)

        # Calculate average commits per day
        avg_commits = total_commits / active_days if active_days > 0 else 0.0

        # Collect author information
        author_commits: dict[str, int] = {}
        for commit in commits:
            author_name = commit.author.name
            author_commits[author_name] = author_commits.get(author_name, 0) + 1

        total_authors = len(author_commits)

        # Get activity patterns
        weekly_stats = self.get_weekly_stats(commits)
        hourly_stats = self.get_hourly_stats(commits)

        # Get contribution calendar
        contribution_calendar = self.get_contribution_calendar(commits, days=calendar_days)

        # Determine reference date
        if today is None:
            today = datetime.now(timezone.utc)

        return StreakStats(
            current_streak=self.get_current_streak(commits, today),
            longest_streak=self.get_longest_streak(commits),
            total_days=total_days,
            total_commits=total_commits,
            active_days=active_days,
            average_commits_per_day=avg_commits,
            first_commit_date=first_date,
            last_commit_date=last_date,
            calculated_at=datetime.now(timezone.utc),
            daily_commits=daily_commits,
            weekly_stats=weekly_stats,
            hourly_stats=hourly_stats,
            total_authors=total_authors,
            author_commits=author_commits,
            contribution_calendar=contribution_calendar,
        )

    def get_contribution_calendar(
        self,
        commits: list[Commit] | None = None,
        days: int = 365,
    ) -> dict[str, int]:
        """
        Get contribution counts for each day.

        Args:
            commits: List of commits to analyze.
            days: Number of days to include.

        Returns:
            Dictionary mapping date keys to commit counts.
        """
        if commits is None:
            commits = self._parser.parse_commits()

        daily_commits = self._get_daily_commits(commits)
        result: dict[str, int] = {}

        # Build calendar for specified days
        if days > 0:
            today = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            start_date = today - timedelta(days=days - 1)

            current = start_date
            while current <= today:
                date_key = current.strftime("%Y-%m-%d")
                result[date_key] = daily_commits.get(date_key, DailyCommit(date=current)).count
                current += timedelta(days=1)

        return result

    def get_weekly_stats(
        self,
        commits: list[Commit] | None = None,
    ) -> dict[int, int]:
        """
        Get commit counts by day of week (0=Monday, 6=Sunday).

        Args:
            commits: List of commits to analyze.

        Returns:
            Dictionary mapping weekday to commit count.
        """
        if commits is None:
            commits = self._parser.parse_commits()

        weekly: dict[int, int] = {i: 0 for i in range(7)}

        for commit in commits:
            weekday = self._normalize_date(commit.date).weekday()
            weekly[weekday] += 1

        return weekly

    def get_hourly_stats(
        self,
        commits: list[Commit] | None = None,
    ) -> dict[int, int]:
        """
        Get commit counts by hour of day (0-23).

        Args:
            commits: List of commits to analyze.

        Returns:
            Dictionary mapping hour to commit count.
        """
        if commits is None:
            commits = self._parser.parse_commits()

        hourly: dict[int, int] = {i: 0 for i in range(24)}

        for commit in commits:
            # Get hour in UTC
            date = self._normalize_date(commit.date)
            hourly[date.hour] += 1

        return hourly
