"""
Multi-repository aggregator for git-streak.

This module provides functionality to aggregate statistics from multiple
git repositories into a unified report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from git_streak.history import CommitHistoryParser
from git_streak.scanner import RepositoryScanResult, RepositoryScanner, ScanOptions
from git_streak.streak import DailyCommit, StreakCalculator, StreakStats

if TYPE_CHECKING:
    from git_streak.scanner import RepositoryScanResult


@dataclass
class RepoStats:
    """Statistics for a single repository."""

    name: str
    path: Path
    stats: StreakStats | None = None
    scan_result: RepositoryScanResult | None = None
    error: str | None = None

    @property
    def has_stats(self) -> bool:
        """Check if statistics are available."""
        return self.stats is not None


@dataclass
class AggregatedStats:
    """
    Aggregated statistics across multiple repositories.

    Combines statistics from multiple repositories to provide
    a unified view of contribution activity.
    """

    # Overall summary
    total_repositories: int = 0
    repositories_analyzed: int = 0
    repositories_with_commits: int = 0

    # Aggregated commit statistics
    total_commits: int = 0
    total_active_days: int = 0
    unique_authors: set[str] = field(default_factory=set)

    # Streak statistics (best across all repos)
    max_current_streak: int = 0
    max_longest_streak: int = 0
    max_longest_streak_repo: str = ""

    # Combined date range
    earliest_commit: datetime | None = None
    latest_commit: datetime | None = None

    # Daily commit counts across all repos
    combined_daily_commits: dict[str, DailyCommit] = field(default_factory=dict)

    # Weekly stats (aggregated)
    combined_weekly_stats: dict[int, int] = field(default_factory=lambda: {i: 0 for i in range(7)})

    # Hourly stats (aggregated)
    combined_hourly_stats: dict[int, int] = field(default_factory=lambda: {i: 0 for i in range(24)})

    # Per-repository statistics
    repository_stats: list[RepoStats] = field(default_factory=list)

    # Overall contribution calendar
    contribution_calendar: dict[str, int] = field(default_factory=dict)

    # Calculated timestamp
    calculated_at: datetime | None = None

    @property
    def total_authors(self) -> int:
        """Get total unique authors."""
        return len(self.unique_authors)

    @property
    def contribution_rate(self) -> float:
        """Calculate overall contribution rate."""
        if not self.combined_daily_commits:
            return 0.0
        active_days = sum(1 for dc in self.combined_daily_commits.values() if dc.count > 0)
        total_days = len(self.combined_daily_commits)
        return round(active_days / total_days, 2) if total_days > 0 else 0.0

    @property
    def average_commits_per_day(self) -> float:
        """Calculate average commits per active day."""
        active_days = sum(1 for dc in self.combined_daily_commits.values() if dc.count > 0)
        if active_days == 0:
            return 0.0
        return round(self.total_commits / active_days, 2)

    def get_top_repositories(
        self,
        limit: int = 10,
        sort_by: str = "commits",
    ) -> list[RepoStats]:
        """
        Get top repositories sorted by specified criteria.

        Args:
            limit: Maximum number of repositories to return.
            sort_by: Sort criterion ("commits", "streak", "active_days").

        Returns:
            List of top RepoStats objects.
        """
        valid_stats = [r for r in self.repository_stats if r.has_stats]
        
        if sort_by == "commits":
            return sorted(
                valid_stats,
                key=lambda r: r.stats.total_commits if r.stats else 0,
                reverse=True,
            )[:limit]
        elif sort_by == "streak":
            return sorted(
                valid_stats,
                key=lambda r: r.stats.longest_streak if r.stats else 0,
                reverse=True,
            )[:limit]
        elif sort_by == "active_days":
            return sorted(
                valid_stats,
                key=lambda r: r.stats.active_days if r.stats else 0,
                reverse=True,
            )[:limit]
        else:
            return valid_stats[:limit]

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "total_repositories": self.total_repositories,
            "repositories_analyzed": self.repositories_analyzed,
            "repositories_with_commits": self.repositories_with_commits,
            "total_commits": self.total_commits,
            "total_active_days": self.total_active_days,
            "total_authors": self.total_authors,
            "max_current_streak": self.max_current_streak,
            "max_longest_streak": self.max_longest_streak,
            "max_longest_streak_repo": self.max_longest_streak_repo,
            "earliest_commit": self.earliest_commit.isoformat() if self.earliest_commit else None,
            "latest_commit": self.latest_commit.isoformat() if self.latest_commit else None,
            "contribution_rate": self.contribution_rate,
            "average_commits_per_day": self.average_commits_per_day,
            "calculated_at": self.calculated_at.isoformat() if self.calculated_at else None,
        }


class StatsAggregator:
    """
    Aggregates statistics from multiple git repositories.

    Scans a directory tree for git repositories and calculates
    combined statistics across all found repositories.

    Example:
        >>> aggregator = StatsAggregator()
        >>> result = aggregator.aggregate(
        ...     root_path=Path("/path/to/workspace"),
        ...     days_range=365,
        ... )
        >>> print(f"Total commits across all repos: {result.total_commits}")
    """

    def __init__(
        self,
        exclude_patterns: set[str] | None = None,
        max_depth: int = 3,
    ):
        """
        Initialize the stats aggregator.

        Args:
            exclude_patterns: Patterns to exclude from scanning.
            max_depth: Maximum directory depth to scan.
        """
        self.exclude_patterns = exclude_patterns or {
            "node_modules",
            ".venv",
            "venv",
            "__pycache__",
            ".git",
            "dist",
            "build",
            ".tox",
            ".pytest_cache",
        }
        self.max_depth = max_depth

    def aggregate(
        self,
        root_path: Path,
        days_range: int = 365,
        exclude_branches: set[str] | None = None,
        exclude_paths: set[str] | None = None,
        verbose: bool = False,
        progress_callback: callable | None = None,
    ) -> AggregatedStats:
        """
        Aggregate statistics from all repositories under root_path.

        Args:
            root_path: Root directory to scan.
            days_range: Number of days to analyze.
            exclude_branches: Branches to exclude from each repo.
            exclude_paths: Paths to exclude from each repo.
            verbose: Enable verbose output.
            progress_callback: Optional callback for progress updates.

        Returns:
            AggregatedStats with combined statistics.
        """
        exclude_branches = exclude_branches or set()
        exclude_paths = exclude_paths or set()

        # Scan for repositories
        scan_options = ScanOptions(
            max_depth=self.max_depth,
            exclude_patterns=self.exclude_patterns,
        )
        scanner = RepositoryScanner(scan_options)

        result = AggregatedStats(calculated_at=datetime.now(timezone.utc))
        repositories: list[RepositoryScanResult] = []

        # Collect all repositories
        for repo_result in scanner.scan_repositories(root_path):
            repositories.append(repo_result)

        result.total_repositories = len(repositories)

        if verbose:
            print(f"Found {len(repositories)} repositories")

        # Process each repository
        for idx, repo_result in enumerate(repositories):
            if verbose:
                print(f"Processing {idx + 1}/{len(repositories)}: {repo_result.name}")

            if progress_callback:
                progress_callback(idx + 1, len(repositories), repo_result.name)

            repo_stats = self._analyze_repository(
                repo_result.path,
                days_range,
                exclude_branches,
                exclude_paths,
            )

            result.repository_stats.append(repo_stats)

            if repo_stats.stats:
                result.repositories_analyzed += 1
                self._merge_repo_stats(result, repo_stats, repo_result)

        return result

    def _analyze_repository(
        self,
        repo_path: Path,
        days_range: int,
        exclude_branches: set[str],
        exclude_paths: set[str],
    ) -> RepoStats:
        """
        Analyze a single repository.

        Args:
            repo_path: Path to the repository.
            days_range: Number of days to analyze.
            exclude_branches: Branches to exclude.
            exclude_paths: Paths to exclude.

        Returns:
            RepoStats with analysis results.
        """
        repo_stats = RepoStats(name=repo_path.name, path=repo_path)

        try:
            # Create parser and calculator
            parser = CommitHistoryParser(
                repo_path=repo_path,
                exclude_branches=exclude_branches,
                exclude_paths=exclude_paths,
            )

            commits = parser.parse_commits()
            calculator = StreakCalculator(parser)
            stats = calculator.calculate(
                commits=commits,
                today=datetime.now(timezone.utc),
                calendar_days=days_range,
            )

            repo_stats.stats = stats

        except Exception as e:
            repo_stats.error = str(e)

        return repo_stats

    def _merge_repo_stats(
        self,
        aggregated: AggregatedStats,
        repo_stats: RepoStats,
        scan_result: RepositoryScanResult,
    ) -> None:
        """
        Merge repository stats into aggregated stats.

        Args:
            aggregated: AggregatedStats to merge into.
            repo_stats: Repository statistics to merge.
            scan_result: Original scan result.
        """
        if not repo_stats.stats:
            return

        stats = repo_stats.stats

        # Update basic counts
        aggregated.total_commits += stats.total_commits
        aggregated.total_active_days += stats.active_days

        if stats.has_commits():
            aggregated.repositories_with_commits += 1

        # Track unique authors
        if stats.author_commits:
            aggregated.unique_authors.update(stats.author_commits.keys())

        # Track streaks
        if stats.longest_streak > aggregated.max_longest_streak:
            aggregated.max_longest_streak = stats.longest_streak
            aggregated.max_longest_streak_repo = repo_stats.name

        aggregated.max_current_streak = max(
            aggregated.max_current_streak,
            stats.current_streak,
        )

        # Update date range
        if stats.first_commit_date:
            if aggregated.earliest_commit is None or stats.first_commit_date < aggregated.earliest_commit:
                aggregated.earliest_commit = stats.first_commit_date

        if stats.last_commit_date:
            if aggregated.latest_commit is None or stats.last_commit_date > aggregated.latest_commit:
                aggregated.latest_commit = stats.last_commit_date

        # Merge daily commits
        if stats.daily_commits:
            for date_key, daily in stats.daily_commits.items():
                if date_key in aggregated.combined_daily_commits:
                    existing = aggregated.combined_daily_commits[date_key]
                    existing.count += daily.count
                    if daily.authors:
                        existing.authors.update(daily.authors)
                else:
                    aggregated.combined_daily_commits[date_key] = DailyCommit(
                        date=daily.date,
                        count=daily.count,
                        authors=daily.authors.copy() if daily.authors else set(),
                    )

        # Merge weekly stats
        if stats.weekly_stats:
            for day, count in stats.weekly_stats.items():
                aggregated.combined_weekly_stats[day] = (
                    aggregated.combined_weekly_stats.get(day, 0) + count
                )

        # Merge hourly stats
        if stats.hourly_stats:
            for hour, count in stats.hourly_stats.items():
                aggregated.combined_hourly_stats[hour] = (
                    aggregated.combined_hourly_stats.get(hour, 0) + count
                )

        # Merge contribution calendar
        if stats.contribution_calendar:
            for date_key, count in stats.contribution_calendar.items():
                aggregated.contribution_calendar[date_key] = (
                    aggregated.contribution_calendar.get(date_key, 0) + count
                )


def aggregate_repositories(
    root_path: Path,
    days_range: int = 365,
    exclude_branches: set[str] | None = None,
    exclude_paths: set[str] | None = None,
) -> AggregatedStats:
    """
    Convenience function to aggregate repository statistics.

    Args:
        root_path: Root directory to scan.
        days_range: Number of days to analyze.
        exclude_branches: Branches to exclude.
        exclude_paths: Paths to exclude.

    Returns:
        AggregatedStats with combined statistics.
    """
    aggregator = StatsAggregator()
    return aggregator.aggregate(
        root_path=root_path,
        days_range=days_range,
        exclude_branches=exclude_branches,
        exclude_paths=exclude_paths,
    )
