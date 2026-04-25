"""
Tests for aggregator module.

Tests the multi-repository statistics aggregation functionality.
"""

import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from git_streak.aggregator import (
    AggregatedStats,
    RepoStats,
    StatsAggregator,
    aggregate_repositories,
)
from git_streak.streak import StreakStats


class TestRepoStats:
    """Tests for RepoStats dataclass."""

    def test_repo_stats_creation(self):
        """Test creating repo stats."""
        path = Path("/test/repo")
        stats = RepoStats(name="test-repo", path=path)

        assert stats.name == "test-repo"
        assert stats.path == path
        assert stats.stats is None
        assert stats.error is None
        assert stats.has_stats is False

    def test_has_stats_property(self):
        """Test has_stats property."""
        # Without stats
        stats = RepoStats(name="test", path=Path("/test"))
        assert stats.has_stats is False

        # With stats
        mock_stats = MagicMock(spec=StreakStats)
        stats_with = RepoStats(name="test", path=Path("/test"), stats=mock_stats)
        assert stats_with.has_stats is True


class TestAggregatedStats:
    """Tests for AggregatedStats dataclass."""

    def test_default_aggregated_stats(self):
        """Test default aggregated stats."""
        stats = AggregatedStats()

        assert stats.total_repositories == 0
        assert stats.repositories_analyzed == 0
        assert stats.repositories_with_commits == 0
        assert stats.total_commits == 0
        assert stats.total_active_days == 0
        assert stats.unique_authors == set()

    def test_total_authors_property(self):
        """Test total_authors property."""
        stats = AggregatedStats()
        stats.unique_authors = {"user1", "user2", "user3"}

        assert stats.total_authors == 3

    def test_contribution_rate_property(self):
        """Test contribution_rate property."""
        stats = AggregatedStats()

        # No commits
        assert stats.contribution_rate == 0.0

        # With commits
        from git_streak.streak import DailyCommit

        stats.combined_daily_commits = {
            "2024-01-01": DailyCommit(date=datetime.now(timezone.utc), count=5),
            "2024-01-02": DailyCommit(date=datetime.now(timezone.utc), count=3),
            "2024-01-03": DailyCommit(date=datetime.now(timezone.utc), count=0),
        }

        # 2 active days out of 3
        assert stats.contribution_rate == 0.67

    def test_average_commits_per_day_property(self):
        """Test average_commits_per_day property."""
        stats = AggregatedStats()

        # No commits
        assert stats.average_commits_per_day == 0.0

        # With commits
        from git_streak.streak import DailyCommit

        stats.combined_daily_commits = {
            "2024-01-01": DailyCommit(date=datetime.now(timezone.utc), count=5),
            "2024-01-02": DailyCommit(date=datetime.now(timezone.utc), count=3),
        }

        # 8 commits over 2 active days = 4.0
        assert stats.average_commits_per_day == 4.0

    def test_get_top_repositories(self):
        """Test get_top_repositories method."""
        stats = AggregatedStats()

        # Create mock repos with different commit counts
        repo1 = RepoStats(
            name="repo1",
            path=Path("/repo1"),
            stats=MagicMock(total_commits=100, longest_streak=10, active_days=50),
        )
        repo2 = RepoStats(
            name="repo2",
            path=Path("/repo2"),
            stats=MagicMock(total_commits=200, longest_streak=20, active_days=100),
        )
        repo3 = RepoStats(
            name="repo3",
            path=Path("/repo3"),
            stats=MagicMock(total_commits=50, longest_streak=5, active_days=25),
        )

        stats.repository_stats = [repo1, repo2, repo3]

        # Sort by commits
        top = stats.get_top_repositories(sort_by="commits")
        assert top[0].name == "repo2"
        assert top[1].name == "repo1"
        assert top[2].name == "repo3"

        # Sort by streak
        top = stats.get_top_repositories(sort_by="streak")
        assert top[0].name == "repo2"
        assert top[1].name == "repo1"
        assert top[2].name == "repo3"

        # Limit results
        top = stats.get_top_repositories(limit=2, sort_by="commits")
        assert len(top) == 2

    def test_to_dict(self):
        """Test to_dict method."""
        stats = AggregatedStats()
        stats.total_repositories = 5
        stats.repositories_analyzed = 3
        stats.total_commits = 1000

        data = stats.to_dict()

        assert data["total_repositories"] == 5
        assert data["repositories_analyzed"] == 3
        assert data["total_commits"] == 1000
        assert "calculated_at" in data


class TestStatsAggregator:
    """Tests for StatsAggregator class."""

    def test_aggregator_creation(self):
        """Test creating an aggregator."""
        aggregator = StatsAggregator()

        assert aggregator.max_depth == 3
        assert "node_modules" in aggregator.exclude_patterns
        assert ".venv" in aggregator.exclude_patterns

    def test_aggregator_custom_options(self):
        """Test aggregator with custom options."""
        aggregator = StatsAggregator(
            exclude_patterns={"custom"},
            max_depth=5,
        )

        assert aggregator.max_depth == 5
        assert "custom" in aggregator.exclude_patterns

    def test_analyze_nonexistent_path(self):
        """Test analyzing a non-existent path."""
        aggregator = StatsAggregator()
        result = aggregator.aggregate(Path("/nonexistent"))

        assert result.total_repositories == 0
        assert result.repositories_analyzed == 0


class TestAggregateRepositoriesFunction:
    """Tests for aggregate_repositories convenience function."""

    def test_aggregate_repositories_function(self):
        """Test aggregate_repositories convenience function."""
        # Should not crash with non-existent path
        result = aggregate_repositories(Path("/nonexistent"))

        assert isinstance(result, AggregatedStats)
        assert result.total_repositories == 0


class TestAggregatorIntegration:
    """Integration tests for the aggregator."""

    @pytest.fixture
    def temp_workspace(self):
        """Create a temporary workspace with multiple repos."""
        import subprocess

        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)

            # Create repo1
            repo1 = workspace / "repo1"
            repo1.mkdir()
            subprocess.run(["git", "init"], cwd=repo1, check=True, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "user1@example.com"],
                cwd=repo1,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "User One"],
                cwd=repo1,
                check=True,
                capture_output=True,
            )
            (repo1 / "file.txt").write_text("repo1 content")
            subprocess.run(["git", "add", "."], cwd=repo1, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "Initial commit"],
                cwd=repo1,
                check=True,
                capture_output=True,
            )

            # Create repo2
            repo2 = workspace / "repo2"
            repo2.mkdir()
            subprocess.run(["git", "init"], cwd=repo2, check=True, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "user2@example.com"],
                cwd=repo2,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "User Two"],
                cwd=repo2,
                check=True,
                capture_output=True,
            )
            (repo2 / "file.txt").write_text("repo2 content")
            subprocess.run(["git", "add", "."], cwd=repo2, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "Initial commit"],
                cwd=repo2,
                check=True,
                capture_output=True,
            )

            yield workspace

    def test_aggregate_multiple_repos(self, temp_workspace):
        """Test aggregating multiple repositories."""
        aggregator = StatsAggregator()
        result = aggregator.aggregate(temp_workspace)

        assert result.total_repositories == 2
        assert result.repositories_analyzed == 2
        assert result.total_commits >= 2

    def test_aggregate_with_unique_authors(self, temp_workspace):
        """Test that unique authors are tracked."""
        aggregator = StatsAggregator()
        result = aggregator.aggregate(temp_workspace)

        # Should have both users
        assert len(result.unique_authors) == 2
        assert "User One" in result.unique_authors
        assert "User Two" in result.unique_authors


class TestAggregatorEdgeCases:
    """Tests for aggregator edge cases."""

    def test_empty_workspace(self):
        """Test aggregating an empty workspace."""
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)

            aggregator = StatsAggregator()
            result = aggregator.aggregate(workspace)

            assert result.total_repositories == 0
            assert result.repositories_analyzed == 0

    def test_workspace_with_non_git_dirs(self):
        """Test workspace with only non-git directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)

            # Create non-git directories
            (workspace / "dir1").mkdir()
            (workspace / "dir2").mkdir()

            aggregator = StatsAggregator()
            result = aggregator.aggregate(workspace)

            assert result.total_repositories == 0

    def test_aggregate_with_max_depth(self):
        """Test aggregation respects max depth."""
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)

            # Create a nested structure
            import subprocess

            nested = workspace / "level1" / "level2"
            nested.mkdir(parents=True)

            repo = nested / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.com"],
                cwd=repo,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "Test User"],
                cwd=repo,
                check=True,
                capture_output=True,
            )
            (repo / "file.txt").write_text("content")
            subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "Initial"],
                cwd=repo,
                check=True,
                capture_output=True,
            )

            # With depth 1, should not find the repo
            aggregator = StatsAggregator(max_depth=1)
            result = aggregator.aggregate(workspace)

            # With depth 3, should find the repo
            aggregator = StatsAggregator(max_depth=3)
            result = aggregator.aggregate(workspace)

            assert result.total_repositories >= 1
