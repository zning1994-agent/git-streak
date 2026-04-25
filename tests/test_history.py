"""
Tests for CommitHistoryParser module.
"""

import os
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from git_streak.history import (
    AuthorStats,
    CommitEntry,
    CommitFilter,
    CommitHistoryParser,
    DateRange,
    HistoryError,
    WildcardMatcher,
)


class TestCommitEntry:
    """Tests for CommitEntry dataclass."""

    def test_commit_entry_creation(self):
        """Test creating a CommitEntry."""
        entry = CommitEntry(
            hash="abc123",
            author="Test User",
            email="test@example.com",
            date=datetime.now(timezone.utc),
            message="Test commit",
            files_changed=["file1.txt"],
        )

        assert entry.hash == "abc123"
        assert entry.author == "Test User"
        assert entry.files_changed == ["file1.txt"]

    def test_commit_entry_files_count(self):
        """Test files_count property."""
        entry = CommitEntry(
            hash="abc123",
            author="Test",
            email="test@example.com",
            date=datetime.now(timezone.utc),
            message="Test",
            files_changed=["file1.txt", "file2.txt", "file3.txt"],
        )

        assert entry.files_count == 3

    def test_commit_entry_is_merge(self):
        """Test is_merge property."""
        entry = CommitEntry(
            hash="abc123",
            author="Test",
            email="test@example.com",
            date=datetime.now(timezone.utc),
            message="Merge branch 'feature'",
            files_changed=[],
        )

        assert entry.is_merge is True

    def test_commit_entry_to_dict(self):
        """Test to_dict method."""
        now = datetime.now(timezone.utc)
        entry = CommitEntry(
            hash="abc123",
            author="Test",
            email="test@example.com",
            date=now,
            message="Test",
            files_changed=["file.txt"],
        )

        data = entry.to_dict()

        assert isinstance(data, dict)
        assert data["hash"] == "abc123"
        assert data["author"] == "Test"
        assert data["message"] == "Test"


class TestAuthorStats:
    """Tests for AuthorStats dataclass."""

    def test_author_stats_creation(self):
        """Test creating AuthorStats."""
        stats = AuthorStats(
            name="Test User",
            email="test@example.com",
            commit_count=10,
            first_commit=datetime(2024, 1, 1, tzinfo=timezone.utc),
            last_commit=datetime(2024, 6, 1, tzinfo=timezone.utc),
        )

        assert stats.name == "Test User"
        assert stats.commit_count == 10

    def test_author_stats_to_dict(self):
        """Test to_dict method."""
        stats = AuthorStats(
            name="Test",
            email="test@example.com",
            commit_count=5,
            first_commit=datetime(2024, 1, 1, tzinfo=timezone.utc),
            last_commit=datetime(2024, 6, 1, tzinfo=timezone.utc),
        )

        data = stats.to_dict()

        assert isinstance(data, dict)
        assert data["name"] == "Test"
        assert data["commit_count"] == 5


class TestDateRange:
    """Tests for DateRange dataclass."""

    def test_date_range_creation(self):
        """Test creating DateRange."""
        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)

        date_range = DateRange(start=week_ago, end=now)

        assert date_range.start == week_ago
        assert date_range.end == now

    def test_date_range_default(self):
        """Test DateRange default (unbounded)."""
        date_range = DateRange()

        assert date_range.start is None
        assert date_range.end is None

    def test_date_range_contains(self):
        """Test date containment check."""
        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)
        two_weeks_ago = now - timedelta(days=14)

        date_range = DateRange(start=week_ago, end=now)

        assert now in date_range
        assert week_ago in date_range
        assert two_weeks_ago not in date_range

    def test_date_range_only_start(self):
        """Test DateRange with only start date."""
        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)

        date_range = DateRange(start=week_ago)

        assert now in date_range
        assert week_ago in date_range

    def test_date_range_only_end(self):
        """Test DateRange with only end date."""
        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)

        date_range = DateRange(end=now)

        assert now in date_range
        assert week_ago in date_range


class TestWildcardMatcher:
    """Tests for WildcardMatcher utility."""

    def test_exact_match(self):
        """Test exact string matching."""
        matcher = WildcardMatcher(["file.txt", "README.md"])

        assert matcher.matches("file.txt") is True
        assert matcher.matches("README.md") is True
        assert matcher.matches("other.txt") is False

    def test_glob_pattern(self):
        """Test glob pattern matching."""
        matcher = WildcardMatcher(["*.txt", "*.py"])

        assert matcher.matches("file.txt") is True
        assert matcher.matches("script.py") is True
        assert matcher.matches("file.md") is False

    def test_directory_pattern(self):
        """Test directory pattern matching."""
        matcher = WildcardMatcher(["src/**/*.py", "tests/**/*.py"])

        assert matcher.matches("src/main.py") is True
        assert matcher.matches("tests/test_main.py") is True
        assert matcher.matches("docs/readme.txt") is False

    def test_negation_pattern(self):
        """Test negation pattern."""
        matcher = WildcardMatcher(["*.txt", "!important.txt"])

        assert matcher.matches("file.txt") is True
        assert matcher.matches("important.txt") is False

    def test_empty_patterns(self):
        """Test empty patterns (matches nothing)."""
        matcher = WildcardMatcher([])

        assert matcher.matches("file.txt") is False


class TestCommitFilter:
    """Tests for CommitFilter dataclass."""

    def test_filter_creation(self):
        """Test creating CommitFilter."""
        exclude_branches = ["feature-branch", "develop"]
        exclude_paths = ["*.lock", "dist/**"]

        filter_obj = CommitFilter(
            exclude_branches=exclude_branches,
            exclude_paths=exclude_paths,
            date_range=DateRange(),
        )

        assert filter_obj.exclude_branches == exclude_branches
        assert filter_obj.exclude_paths == exclude_paths

    def test_filter_default(self):
        """Test default CommitFilter."""
        filter_obj = CommitFilter()

        assert filter_obj.exclude_branches == []
        assert filter_obj.exclude_paths == []
        assert filter_obj.include_merges is True
        assert filter_obj.author is None


class TestCommitHistoryParser:
    """Tests for CommitHistoryParser class."""

    @pytest.fixture
    def parser(self, git_repo):
        """Create a parser for testing."""
        return CommitHistoryParser(git_repo)

    def test_parser_initialization(self, git_repo):
        """Test parser initialization."""
        parser = CommitHistoryParser(git_repo)

        assert parser.repository == git_repo
        assert parser.default_branch == "main"

    def test_parser_with_custom_branch(self, git_repo):
        """Test parser with custom branch."""
        parser = CommitHistoryParser(git_repo, branch="develop")

        assert parser.branch == "develop"

    def test_get_commits_returns_list(self, parser):
        """Test that get_commits returns a list."""
        commits = parser.get_commits()

        assert isinstance(commits, list)

    def test_get_commits_with_limit(self, parser):
        """Test get_commits with limit."""
        commits = parser.get_commits(limit=5)

        assert len(commits) <= 5

    def test_get_commits_with_date_range(self, parser):
        """Test get_commits with date range."""
        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)

        date_range = DateRange(start=week_ago, end=now)
        commits = parser.get_commits(date_range=date_range)

        for commit in commits:
            assert commit.date >= week_ago
            assert commit.date <= now

    def test_get_commits_filtered_by_path(self, git_repo):
        """Test get_commits filtered by path."""
        # Create a subdirectory with files
        subdir = git_repo / "src"
        subdir.mkdir()
        (subdir / "main.py").write_text("# main")
        subprocess.run(["git", "add", "src/"], cwd=git_repo, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "Add src/main.py"],
            cwd=git_repo,
            capture_output=True,
        )

        parser = CommitHistoryParser(git_repo)
        commits = parser.get_commits(path="src/")

        for commit in commits:
            if commit.files_changed:
                assert any(
                    f.startswith("src/") for f in commit.files_changed
                ) or commit.files_changed == ["src/"]

    def test_get_authors(self, parser):
        """Test getting author statistics."""
        authors = parser.get_authors()

        assert isinstance(authors, list)
        if authors:
            assert isinstance(authors[0], AuthorStats)
            assert authors[0].name == "Test User"

    def test_get_commit_count(self, parser):
        """Test getting commit count."""
        count = parser.get_commit_count()

        assert isinstance(count, int)
        assert count >= 0

    def test_get_first_commit_date(self, parser):
        """Test getting first commit date."""
        first_date = parser.get_first_commit_date()

        assert first_date is None or isinstance(first_date, datetime)

    def test_get_last_commit_date(self, parser):
        """Test getting last commit date."""
        last_date = parser.get_last_commit_date()

        assert last_date is None or isinstance(last_date, datetime)

    def test_get_commits_by_author(self, parser):
        """Test getting commits by specific author."""
        commits = parser.get_commits(author="Test User")

        for commit in commits:
            assert commit.author == "Test User"

    def test_get_commits_branch_exclusion(self, git_repo):
        """Test branch exclusion."""
        # Create a feature branch with commits
        subprocess.run(
            ["git", "checkout", "-b", "feature"],
            cwd=git_repo,
            capture_output=True,
        )
        (git_repo / "feature.txt").write_text("feature")
        subprocess.run(["git", "add", "feature.txt"], cwd=git_repo, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "Feature commit"],
            cwd=git_repo,
            capture_output=True,
        )

        # Switch back to main
        subprocess.run(
            ["git", "checkout", "main"],
            cwd=git_repo,
            capture_output=True,
        )

        # Parse without exclusion should include feature commits when on that branch
        parser = CommitHistoryParser(git_repo, branch="feature")
        commits = parser.get_commits()
        feature_commits = [c for c in commits if "Feature" in c.message]
        assert len(feature_commits) > 0

    def test_iter_commits(self, parser):
        """Test iterating over commits."""
        count = 0
        for commit in parser.iter_commits(limit=10):
            assert isinstance(commit, CommitEntry)
            count += 1

        assert count <= 10


class TestCommitHistoryParserErrors:
    """Tests for CommitHistoryParser error handling."""

    def test_invalid_repository_raises(self):
        """Test that invalid repository raises error."""
        with pytest.raises(HistoryError):
            CommitHistoryParser("/nonexistent/path")

    def test_get_commits_invalid_date_range(self, git_repo):
        """Test that invalid date range raises error."""
        parser = CommitHistoryParser(git_repo)

        # End before start should raise
        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)

        date_range = DateRange(start=now, end=week_ago)

        with pytest.raises(ValueError):
            list(parser.get_commits(date_range=date_range))


class TestCommitHistoryParserEdgeCases:
    """Tests for edge cases in CommitHistoryParser."""

    def test_empty_repository(self, temp_dir):
        """Test parser with empty repository (no commits)."""
        repo_path = temp_dir / "empty_repo"
        repo_path.mkdir()
        subprocess.run(["git", "init"], cwd=repo_path, capture_output=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=repo_path,
            capture_output=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "Test"],
            cwd=repo_path,
            capture_output=True,
        )

        parser = CommitHistoryParser(repo_path)
        commits = parser.get_commits()

        assert commits == []

    def test_repository_with_merges(self, git_repo, temp_dir):
        """Test parser with merge commits."""
        # Create feature branch
        subprocess.run(
            ["git", "checkout", "-b", "feature"],
            cwd=git_repo,
            capture_output=True,
        )
        (git_repo / "feature.txt").write_text("feature")
        subprocess.run(["git", "add", "."], cwd=git_repo, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "Feature commit"],
            cwd=git_repo,
            capture_output=True,
        )

        # Switch back and merge
        subprocess.run(
            ["git", "checkout", "main"],
            cwd=git_repo,
            capture_output=True,
        )
        subprocess.run(
            ["git", "merge", "feature", "--no-ff"],
            cwd=git_repo,
            capture_output=True,
        )

        parser = CommitHistoryParser(git_repo)
        commits = parser.get_commits()

        # Should have merge commit
        merge_commits = [c for c in commits if c.is_merge]
        assert len(merge_commits) >= 1

    def test_commits_with_special_characters(self, git_repo):
        """Test commits with special characters in messages."""
        special_messages = [
            "Fix: üñîçödé characters",
            "feat: support for 🚀 emojis",
            "fix: quotes 'and\" backticks`",
            "docs: newlines\nand\ttabs",
        ]

        for msg in special_messages:
            (git_repo / f"{msg[:20]}.txt").write_text(msg)
            subprocess.run(["git", "add", "."], cwd=git_repo, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", msg],
                cwd=git_repo,
                capture_output=True,
            )

        parser = CommitHistoryParser(git_repo)
        commits = parser.get_commits(limit=10)

        # Should handle special characters without errors
        assert isinstance(commits, list)

    def test_large_number_of_commits(self, git_repo):
        """Test parser with many commits."""
        # Create many commits
        for i in range(20):
            (git_repo / f"file_{i}.txt").write_text(f"content {i}")
            subprocess.run(["git", "add", "."], cwd=git_repo, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", f"Commit {i}"],
                cwd=git_repo,
                capture_output=True,
            )

        parser = CommitHistoryParser(git_repo)

        # Should handle efficiently with limit
        commits = parser.get_commits(limit=10)
        assert len(commits) == 10

    def test_binary_files_in_commits(self, git_repo):
        """Test commits with binary files."""
        binary_content = bytes([0x00, 0x01, 0x02, 0xFF, 0xFE])
        (git_repo / "binary.bin").write_bytes(binary_content)
        subprocess.run(["git", "add", "binary.bin"], cwd=git_repo, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "Add binary file"],
            cwd=git_repo,
            capture_output=True,
        )

        parser = CommitHistoryParser(git_repo)
        commits = parser.get_commits()

        assert len(commits) > 0
