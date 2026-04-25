"""
Tests for commit history parsing and filtering.
"""

import subprocess
from datetime import datetime, timedelta, timezone

import pytest

from git_streak.history import (
    Author,
    BranchFilter,
    Commit,
    CommitOrder,
    CommitStats,
    CommitHistoryParser,
)


class TestAuthor:
    """Tests for Author class."""

    def test_author_creation(self):
        """Test creating an Author instance."""
        author = Author(name="John Doe", email="john@example.com")
        assert author.name == "John Doe"
        assert author.email == "john@example.com"

    def test_author_equality(self):
        """Test Author equality comparison."""
        author1 = Author(name="John Doe", email="john@example.com")
        author2 = Author(name="John Doe", email="john@example.com")
        author3 = Author(name="Jane Doe", email="jane@example.com")

        assert author1 == author2
        assert author1 != author3

    def test_author_hash(self):
        """Test Author hash for use in sets/dicts."""
        author1 = Author(name="John Doe", email="john@example.com")
        author2 = Author(name="John Doe", email="john@example.com")

        assert hash(author1) == hash(author2)
        assert len({author1, author2}) == 1

    def test_author_to_dict(self):
        """Test Author to_dict method."""
        author = Author(name="John Doe", email="john@example.com")
        data = author.to_dict()

        assert data == {"name": "John Doe", "email": "john@example.com"}


class TestCommit:
    """Tests for Commit class."""

    def test_commit_creation(self):
        """Test creating a Commit instance."""
        now = datetime.now(timezone.utc)
        author = Author(name="John", email="john@example.com")

        commit = Commit(
            hash="abc123def456",
            short_hash="abc123d",
            author=author,
            date=now,
            message="Initial commit",
        )

        assert commit.hash == "abc123def456"
        assert commit.short_hash == "abc123d"
        assert commit.author == author
        assert commit.message == "Initial commit"
        assert commit.files_changed == []
        assert commit.insertions == 0
        assert commit.deletions == 0

    def test_commit_date_only(self):
        """Test date_only property."""
        now = datetime(2024, 1, 15, 14, 30, 45, tzinfo=timezone.utc)
        author = Author(name="John", email="john@example.com")

        commit = Commit(
            hash="abc123",
            short_hash="abc",
            author=author,
            date=now,
            message="Test",
        )

        date_only = commit.date_only
        assert date_only == datetime(2024, 1, 15, 0, 0, 0, tzinfo=timezone.utc)

    def test_commit_to_dict(self):
        """Test Commit to_dict method."""
        now = datetime(2024, 1, 15, tzinfo=timezone.utc)
        author = Author(name="John", email="john@example.com")

        commit = Commit(
            hash="abc123",
            short_hash="abc",
            author=author,
            date=now,
            message="Test commit",
            body="Body text",
            branch="main",
            files_changed=["file1.py", "file2.py"],
            insertions=50,
            deletions=10,
        )

        data = commit.to_dict()
        assert data["hash"] == "abc123"
        assert data["short_hash"] == "abc"
        assert data["author"] == {"name": "John", "email": "john@example.com"}
        assert data["message"] == "Test commit"
        assert data["branch"] == "main"
        assert data["files_changed"] == ["file1.py", "file2.py"]
        assert data["insertions"] == 50
        assert data["deletions"] == 10


class TestCommitStats:
    """Tests for CommitStats class."""

    def test_commit_stats_creation(self):
        """Test creating CommitStats instance."""
        stats = CommitStats()
        assert stats.total_commits == 0
        assert stats.total_insertions == 0
        assert stats.total_deletions == 0
        assert stats.authors == {}
        assert stats.files_changed == set()
        assert stats.first_commit_date is None
        assert stats.last_commit_date is None

    def test_add_author(self):
        """Test adding author to stats."""
        stats = CommitStats()
        stats.add_author("John")
        stats.add_author("John")
        stats.add_author("Jane")

        assert stats.authors == {"John": 2, "Jane": 1}

    def test_commit_stats_to_dict(self):
        """Test CommitStats to_dict method."""
        stats = CommitStats()
        stats.total_commits = 10
        stats.total_insertions = 100
        stats.total_deletions = 50
        stats.add_author("John")
        stats.files_changed = {"file1.py", "file2.py"}
        first_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
        stats.first_commit_date = first_date
        stats.last_commit_date = datetime(2024, 1, 15, tzinfo=timezone.utc)

        data = stats.to_dict()
        assert data["total_commits"] == 10
        assert data["total_insertions"] == 100
        assert data["total_deletions"] == 50
        assert data["authors"] == {"John": 1}
        assert data["files_changed"] == 2


class TestCommitHistoryParser:
    """Tests for CommitHistoryParser class."""

    def test_parser_init(self, git_repo):
        """Test parser initialization."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)

        assert parser._repo == repo
        assert parser.exclude_branches == set()
        assert parser.exclude_paths == set()

    def test_parser_with_exclusions(self, git_repo):
        """Test parser with exclusion lists."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(
            repo,
            exclude_branches=["main", "feature/*"],
            exclude_paths=["*.lock", "dist/"],
        )

        assert "main" in parser.exclude_branches
        assert "*.lock" in parser.exclude_paths

    def test_exclude_branches_setter(self, git_repo):
        """Test setting exclude branches."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)
        parser.exclude_branches = ["main", "develop"]

        assert parser.exclude_branches == {"main", "develop"}

    def test_exclude_paths_setter(self, git_repo):
        """Test setting exclude paths."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)
        parser.exclude_paths = ["*.pyc", "node_modules/"]

        assert parser.exclude_paths == {"*.pyc", "node_modules/"}

    def test_should_exclude_branch_exact(self, git_repo):
        """Test exact branch exclusion."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo, exclude_branches=["main"])

        assert parser.should_exclude_branch("main") is True
        assert parser.should_exclude_branch("develop") is False

    def test_should_exclude_branch_pattern(self, git_repo):
        """Test wildcard pattern branch exclusion."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo, exclude_branches=["feature/*", "bugfix/*"])

        assert parser.should_exclude_branch("feature/new-feature") is True
        assert parser.should_exclude_branch("bugfix/issue-123") is True
        assert parser.should_exclude_branch("main") is False

    def test_should_exclude_path_exact(self, git_repo):
        """Test exact path exclusion."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo, exclude_paths=["package-lock.json"])

        assert parser.should_exclude_path("package-lock.json") is True
        assert parser.should_exclude_path("package.json") is False

    def test_should_exclude_path_pattern(self, git_repo):
        """Test wildcard pattern path exclusion."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo, exclude_paths=["*.lock", "*.min.js"])

        assert parser.should_exclude_path("package-lock.json") is True
        assert parser.should_exclude_path("bundle.min.js") is True
        assert parser.should_exclude_path("main.py") is False

    def test_should_exclude_path_directory(self, git_repo):
        """Test directory path exclusion."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo, exclude_paths=["dist/", "node_modules/"])

        assert parser.should_exclude_path("dist/build.js") is True
        assert parser.should_exclude_path("dist/file.txt") is True
        assert parser.should_exclude_path("node_modules/package/index.js") is True
        assert parser.should_exclude_path("src/main.py") is False

    def test_should_exclude_path_suffix(self, git_repo):
        """Test suffix matching for path exclusion."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo, exclude_paths=["/build", "/dist"])

        assert parser.should_exclude_path("build/file.js") is True
        assert parser.should_exclude_path("app/dist/file.js") is True
        assert parser.should_exclude_path("src/file.js") is False

    def test_parse_commits(self, git_repo):
        """Test parsing commits from repository."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)
        commits = parser.parse_commits()

        assert len(commits) >= 1
        commit = commits[0]
        assert isinstance(commit, Commit)
        assert commit.hash
        assert commit.short_hash
        assert commit.author.name == "Test User"
        assert commit.message == "Initial commit"

    def test_parse_commits_with_date_filter(self, git_repo):
        """Test parsing commits with date filter."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)

        # Get commits from last year
        since = datetime.now(timezone.utc) - timedelta(days=365)
        commits = parser.parse_commits(since=since)

        assert isinstance(commits, list)

    def test_parse_commits_max_count(self, git_repo):
        """Test parsing with max count limit."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)

        commits = parser.parse_commits(max_count=5)
        assert len(commits) <= 5

    def test_iter_commits(self, git_repo):
        """Test iterating over commits."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)

        count = 0
        for commit in parser.iter_commits(max_count=10):
            assert isinstance(commit, Commit)
            count += 1

        assert count >= 1

    def test_get_commit_stats(self, git_repo):
        """Test getting commit statistics."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)

        stats = parser.get_commit_stats()

        assert isinstance(stats, CommitStats)
        assert stats.total_commits >= 1
        assert "Test User" in stats.authors
        assert stats.first_commit_date is not None
        assert stats.last_commit_date is not None

    def test_get_commits_by_date(self, git_repo):
        """Test getting commits by date."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        parser = CommitHistoryParser(repo)

        # Try with today's date
        today = datetime.now(timezone.utc)
        commits = parser.get_commits_by_date(today, days_range=365)

        assert isinstance(commits, list)


class TestBranchFilter:
    """Tests for BranchFilter class."""

    def test_branch_filter_init(self):
        """Test BranchFilter initialization."""
        filter_obj = BranchFilter()
        assert filter_obj.include == []
        assert filter_obj.exclude == []
        assert filter_obj.use_remote is False
        assert filter_obj.use_tags is False

    def test_branch_filter_with_params(self):
        """Test BranchFilter with parameters."""
        filter_obj = BranchFilter(
            include=["feature/*"],
            exclude=["main", "develop"],
            use_remote=True,
            use_tags=True,
        )

        assert filter_obj.include == ["feature/*"]
        assert filter_obj.exclude == ["main", "develop"]
        assert filter_obj.use_remote is True
        assert filter_obj.use_tags is True

    def test_get_branches(self, git_repo):
        """Test getting branches from repository."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        filter_obj = BranchFilter()
        branches = filter_obj.get_branches(repo)

        assert isinstance(branches, list)
        assert "main" in branches

    def test_filter_branches_exclude(self, git_repo):
        """Test branch filtering with exclusions."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)
        filter_obj = BranchFilter(exclude=["main"])
        branches = filter_obj.get_branches(repo)

        assert "main" not in branches

    def test_filter_branches_include(self, git_repo):
        """Test branch filtering with inclusions."""
        from git_streak.repository import Repository

        repo = Repository(git_repo)

        # Create a feature branch
        subprocess.run(
            ["git", "checkout", "-b", "feature/test"],
            cwd=git_repo,
            capture_output=True,
        )

        filter_obj = BranchFilter(include=["feature/*"])
        branches = filter_obj.get_branches(repo)

        assert any(b.startswith("feature/") for b in branches)

        # Switch back to main
        subprocess.run(
            ["git", "checkout", "main"],
            cwd=git_repo,
            capture_output=True,
        )


class TestCommitOrder:
    """Tests for CommitOrder enum."""

    def test_commit_order_values(self):
        """Test CommitOrder enum values."""
        assert CommitOrder.DATE_DESC.value == "date_desc"
        assert CommitOrder.DATE_ASC.value == "date_asc"
        assert CommitOrder.AUTHOR_DATE_DESC.value == "author_date_desc"
        assert CommitOrder.AUTHOR_DATE_ASC.value == "author_date_asc"
