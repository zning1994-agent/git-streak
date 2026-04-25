"""
Git commit history parsing and filtering for git-streak.

This module provides functionality to parse git commit history,
filter commits by branch and path exclusions, and extract commit metadata.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from git_streak.repository import Repository


class CommitOrder(Enum):
    """Sort order for commits."""

    DATE_DESC = "date_desc"
    DATE_ASC = "date_asc"
    AUTHOR_DATE_DESC = "author_date_desc"
    AUTHOR_DATE_ASC = "author_date_asc"


@dataclass
class Author:
    """Represents a commit author."""

    name: str
    email: str

    def __hash__(self) -> int:
        return hash((self.name, self.email))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Author):
            return False
        return self.name == other.name and self.email == other.email

    def to_dict(self) -> dict[str, str]:
        """Convert to dictionary."""
        return {"name": self.name, "email": self.email}


@dataclass
class Commit:
    """Represents a git commit."""

    hash: str
    short_hash: str
    author: Author
    date: datetime
    message: str
    body: str = ""
    branch: str | None = None
    files_changed: list[str] = field(default_factory=list)
    insertions: int = 0
    deletions: int = 0

    @property
    def date_only(self) -> datetime:
        """Get date without time component."""
        return self.date.replace(hour=0, minute=0, second=0, microsecond=0)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "hash": self.hash,
            "short_hash": self.short_hash,
            "author": self.author.to_dict(),
            "date": self.date.isoformat(),
            "message": self.message,
            "body": self.body,
            "branch": self.branch,
            "files_changed": self.files_changed,
            "insertions": self.insertions,
            "deletions": self.deletions,
        }


@dataclass
class CommitStats:
    """Statistics about commits."""

    total_commits: int = 0
    total_insertions: int = 0
    total_deletions: int = 0
    authors: dict[str, int] = field(default_factory=dict)
    files_changed: set[str] = field(default_factory=set)
    first_commit_date: datetime | None = None
    last_commit_date: datetime | None = None

    def add_author(self, author_name: str) -> None:
        """Increment author commit count."""
        self.authors[author_name] = self.authors.get(author_name, 0) + 1

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_commits": self.total_commits,
            "total_insertions": self.total_insertions,
            "total_deletions": self.total_deletions,
            "authors": self.authors,
            "files_changed": len(self.files_changed),
            "first_commit_date": self.first_commit_date.isoformat() if self.first_commit_date else None,
            "last_commit_date": self.last_commit_date.isoformat() if self.last_commit_date else None,
        }


class CommitHistoryParser:
    """
    Parser for git commit history with filtering support.

    Extracts commit information from git log and provides filtering
    by branch, paths, date range, and author.
    """

    # Git log format with all necessary fields
    LOG_FORMAT = "%H%n%h%n%an%n%ae%n%aI%n%s%n%b%n---END---"
    # Field indices
    FIELD_HASH = 0
    FIELD_SHORT_HASH = 1
    FIELD_AUTHOR_NAME = 2
    FIELD_AUTHOR_EMAIL = 3
    FIELD_DATE = 4
    FIELD_SUBJECT = 5
    FIELD_BODY = 6

    def __init__(
        self,
        repository: Repository,
        exclude_branches: list[str] | None = None,
        exclude_paths: list[str] | None = None,
    ):
        """
        Initialize the commit history parser.

        Args:
            repository: Repository instance to parse.
            exclude_branches: List of branch names to exclude.
            exclude_paths: List of path patterns to exclude.
        """
        self._repo = repository
        self._exclude_branches: set[str] = set(exclude_branches or [])
        self._exclude_paths: set[str] = set(exclude_paths or [])

    @property
    def exclude_branches(self) -> set[str]:
        """Get excluded branches."""
        return self._exclude_branches

    @exclude_branches.setter
    def exclude_branches(self, value: list[str]) -> None:
        """Set excluded branches."""
        self._exclude_branches = set(value)

    @property
    def exclude_paths(self) -> set[str]:
        """Get excluded paths."""
        return self._exclude_paths

    @exclude_paths.setter
    def exclude_paths(self, value: list[str]) -> None:
        """Set excluded paths."""
        self._exclude_paths = set(value)

    def should_exclude_branch(self, branch: str) -> bool:
        """
        Check if a branch should be excluded.

        Args:
            branch: Branch name to check.

        Returns:
            True if branch should be excluded.
        """
        if not self._exclude_branches:
            return False

        # Exact match
        if branch in self._exclude_branches:
            return True

        # Pattern matching with wildcards
        for pattern in self._exclude_branches:
            if "*" in pattern:
                import fnmatch
                if fnmatch.fnmatch(branch, pattern):
                    return True

        return False

    def should_exclude_path(self, path: str) -> bool:
        """
        Check if a file path should be excluded.

        Args:
            path: File path to check.

        Returns:
            True if path should be excluded.
        """
        if not self._exclude_paths:
            return False

        for pattern in self._exclude_paths:
            # Exact match
            if path == pattern:
                return True
            # Pattern matching
            if "*" in pattern:
                import fnmatch
                if fnmatch.fnmatch(path, pattern):
                    return True
            # Directory prefix match
            if pattern.endswith("/") and path.startswith(pattern):
                return True
            # Check if path ends with pattern
            if path.endswith(pattern):
                return True

        return False

    def _run_git_log(
        self,
        branch: str | None = None,
        paths: list[str] | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        max_count: int | None = None,
        order: CommitOrder = CommitOrder.DATE_DESC,
    ) -> subprocess.CompletedProcess:
        """
        Run git log command and return result.

        Args:
            branch: Branch to log (None for current).
            paths: Specific paths to log.
            since: Start date filter.
            until: End date filter.
            max_count: Maximum number of commits.
            order: Sort order.

        Returns:
            CompletedProcess result.
        """
        args = ["git", "log", f"--format={self.LOG_FORMAT}"]

        # Add date range filters
        if since:
            args.append(f"--since={since.isoformat()}")
        if until:
            args.append(f"--until={until.isoformat()}")

        # Add max count
        if max_count:
            args.append(f"--max-count={max_count}")

        # Add order
        if order == CommitOrder.DATE_ASC:
            args.append("--date=iso")
        elif order == CommitOrder.DATE_DESC:
            args.append("--date=iso")
            args.append("--reverse")
        elif order == CommitOrder.AUTHOR_DATE_ASC:
            args.append("--author-date-order")
        elif order == CommitOrder.AUTHOR_DATE_DESC:
            args.append("--author-date-order")
            args.append("--reverse")

        # Add branch
        if branch:
            args.append(branch)

        # Add paths
        if paths:
            args.append("--")
            args.extend(paths)

        return subprocess.run(
            args,
            cwd=self._repo.root,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def _parse_commit(self, commit_text: str, branch: str | None = None) -> Commit | None:
        """
        Parse a single commit from git log output.

        Args:
            commit_text: Raw commit text from git log.
            branch: Current branch name.

        Returns:
            Commit object or None if parsing fails.
        """
        try:
            lines = commit_text.strip().split("\n")
            if len(lines) < self.FIELD_BODY:
                return None

            commit_hash = lines[self.FIELD_HASH]
            short_hash = lines[self.FIELD_SHORT_HASH]
            author_name = lines[self.FIELD_AUTHOR_NAME]
            author_email = lines[self.FIELD_AUTHOR_EMAIL]
            date_str = lines[self.FIELD_DATE]
            subject = lines[self.FIELD_SUBJECT]
            body = "\n".join(lines[self.FIELD_BODY:]).strip()

            # Parse date
            date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))

            return Commit(
                hash=commit_hash,
                short_hash=short_hash,
                author=Author(name=author_name, email=author_email),
                date=date,
                message=subject,
                body=body,
                branch=branch,
            )
        except (ValueError, IndexError):
            return None

    def parse_commits(
        self,
        branch: str | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        max_count: int | None = None,
        order: CommitOrder = CommitOrder.DATE_DESC,
    ) -> list[Commit]:
        """
        Parse commits from the repository.

        Args:
            branch: Branch to parse (None for current).
            since: Start date filter.
            until: End date filter.
            max_count: Maximum number of commits.
            order: Sort order.

        Returns:
            List of Commit objects.
        """
        result = self._run_git_log(
            branch=branch,
            since=since,
            until=until,
            max_count=max_count,
            order=order,
        )

        if result.returncode != 0:
            return []

        commits: list[Commit] = []
        # Split by delimiter
        raw_commits = result.stdout.split("---END---")

        for raw_commit in raw_commits:
            raw_commit = raw_commit.strip()
            if not raw_commit:
                continue

            commit = self._parse_commit(raw_commit, branch)
            if commit:
                # Filter by excluded branches
                if branch and self.should_exclude_branch(branch):
                    continue
                commits.append(commit)

        return commits

    def parse_commits_with_files(
        self,
        since: datetime | None = None,
        until: datetime | None = None,
        max_count: int | None = None,
    ) -> list[Commit]:
        """
        Parse commits with file change information.

        This is slower than parse_commits as it runs additional
        git commands per commit, but provides file change details.

        Args:
            since: Start date filter.
            until: End date filter.
            max_count: Maximum number of commits.

        Returns:
            List of Commit objects with file information.
        """
        commits = self.parse_commits(
            since=since,
            until=until,
            max_count=max_count,
        )

        for commit in commits:
            self._add_file_stats(commit)

        return commits

    def _add_file_stats(self, commit: Commit) -> None:
        """
        Add file statistics to a commit.

        Args:
            commit: Commit to add stats to.
        """
        try:
            # Get files changed
            result = subprocess.run(
                ["git", "show", "--name-only", "--format=", commit.hash],
                cwd=self._repo.root,
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                files = result.stdout.strip().split("\n")
                commit.files_changed = [f for f in files if f and not self.should_exclude_path(f)]

            # Get diff stats
            result = subprocess.run(
                ["git", "show", "--format=", "--numstat", commit.hash],
                cwd=self._repo.root,
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    parts = line.split("\t")
                    if len(parts) >= 2:
                        try:
                            insertions = int(parts[0]) if parts[0] != "-" else 0
                            deletions = int(parts[1]) if parts[1] != "-" else 0
                            commit.insertions += insertions
                            commit.deletions += deletions
                        except ValueError:
                            pass
        except (subprocess.SubprocessError, OSError):
            pass

    def iter_commits(
        self,
        branch: str | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        order: CommitOrder = CommitOrder.DATE_DESC,
    ) -> Iterator[Commit]:
        """
        Iterate over commits (memory efficient).

        Args:
            branch: Branch to iterate.
            since: Start date filter.
            until: End date filter.
            order: Sort order.

        Yields:
            Commit objects one at a time.
        """
        result = self._run_git_log(
            branch=branch,
            since=since,
            until=until,
            order=order,
        )

        if result.returncode != 0:
            return

        raw_commits = result.stdout.split("---END---")

        for raw_commit in raw_commits:
            raw_commit = raw_commit.strip()
            if not raw_commit:
                continue

            commit = self._parse_commit(raw_commit, branch)
            if commit:
                yield commit

    def get_commit_stats(
        self,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> CommitStats:
        """
        Calculate commit statistics.

        Args:
            since: Start date filter.
            until: End date filter.

        Returns:
            CommitStats object with aggregated statistics.
        """
        stats = CommitStats()
        commits = self.parse_commits(since=since, until=until)

        for commit in commits:
            stats.total_commits += 1
            stats.total_insertions += commit.insertions
            stats.total_deletions += commit.deletions
            stats.add_author(commit.author.name)
            stats.files_changed.update(commit.files_changed)

            if stats.first_commit_date is None or commit.date < stats.first_commit_date:
                stats.first_commit_date = commit.date

            if stats.last_commit_date is None or commit.date > stats.last_commit_date:
                stats.last_commit_date = commit.date

        return stats

    def get_commits_by_date(
        self,
        date: datetime,
        days_range: int = 1,
    ) -> list[Commit]:
        """
        Get commits within a date range.

        Args:
            date: Reference date.
            days_range: Number of days before and after to include.

        Returns:
            List of commits within the date range.
        """
        start_date = date - timedelta(days=days_range)
        end_date = date + timedelta(days=days_range)

        return self.parse_commits(since=start_date, until=end_date)


class BranchFilter:
    """Filter for selecting branches to analyze."""

    def __init__(
        self,
        include: list[str] | None = None,
        exclude: list[str] | None = None,
        use_remote: bool = False,
        use_tags: bool = False,
    ):
        """
        Initialize branch filter.

        Args:
            include: Branch patterns to include (None for all except excluded).
            exclude: Branch patterns to exclude.
            use_remote: Include remote branches.
            use_tags: Include tags.
        """
        self.include = include or []
        self.exclude = exclude or []
        self.use_remote = use_remote
        self.use_tags = use_tags

    def get_branches(self, repo: Repository) -> list[str]:
        """
        Get list of branches based on filter criteria.

        Args:
            repo: Repository to get branches from.

        Returns:
            List of branch names.
        """
        branches: list[str] = []

        try:
            # Local branches
            result = subprocess.run(
                ["git", "branch", "--format=%(refname:short)"],
                cwd=repo.root,
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                branches.extend(result.stdout.strip().split("\n"))

            # Remote branches
            if self.use_remote:
                result = subprocess.run(
                    ["git", "branch", "-r", "--format=%(refname:short)"],
                    cwd=repo.root,
                    capture_output=True,
                    text=True,
                    timeout=10,
                )

                if result.returncode == 0:
                    remote_branches = [
                        b for b in result.stdout.strip().split("\n")
                        if b and not b.startswith("HEAD")
                    ]
                    branches.extend(remote_branches)

            # Tags
            if self.use_tags:
                result = subprocess.run(
                    ["git", "tag", "--list"],
                    cwd=repo.root,
                    capture_output=True,
                    text=True,
                    timeout=10,
                )

                if result.returncode == 0:
                    tags = [t for t in result.stdout.strip().split("\n") if t]
                    branches.extend(tags)

        except (subprocess.SubprocessError, OSError):
            pass

        # Apply filters
        filtered = self._filter_branches(branches)
        return filtered

    def _filter_branches(self, branches: list[str]) -> list[str]:
        """
        Apply include/exclude filters to branches.

        Args:
            branches: Raw branch list.

        Returns:
            Filtered branch list.
        """
        import fnmatch

        result: list[str] = []

        for branch in branches:
            # Check exclude patterns first
            excluded = False
            for pattern in self.exclude:
                if fnmatch.fnmatch(branch, pattern):
                    excluded = True
                    break

            if excluded:
                continue

            # Check include patterns
            if not self.include:
                result.append(branch)
            else:
                for pattern in self.include:
                    if fnmatch.fnmatch(branch, pattern):
                        result.append(branch)
                        break

        return result
