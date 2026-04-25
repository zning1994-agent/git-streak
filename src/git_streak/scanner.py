"""
Repository scanner for git-streak.

This module provides functionality to scan directories for git repositories
and support multi-repository analysis.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

# Default git directory name
GIT_DIR = ".git"


class ScannerError(Exception):
    """Base exception for scanner-related errors."""
    pass


# Alias for ScannerError
ScanError = ScannerError


class ScanAbortedError(ScannerError):
    """Raised when scanning is aborted by user."""
    pass


@dataclass
class RepositoryScanResult:
    """Result of scanning a single repository."""

    path: Path
    name: str
    is_valid: bool
    error_message: str | None = None
    has_commits: bool = False
    total_commits: int = 0
    current_branch: str | None = None

    @property
    def display_name(self) -> str:
        """Get display name for the repository."""
        return self.name


@dataclass
class ScanOptions:
    """Options for repository scanning."""

    max_depth: int = 3
    exclude_patterns: set[str] = field(default_factory=set)
    include_hidden: bool = False
    follow_symlinks: bool = False
    abort_on_error: bool = False


@dataclass
class ScanSummary:
    """Summary of a repository scan operation."""

    total_found: int = 0
    valid_repositories: int = 0
    repositories_with_commits: int = 0
    total_commits: int = 0
    errors: list[str] = field(default_factory=list)
    scanned_paths: list[Path] = field(default_factory=list)


class RepositoryScanner:
    """
    Scans directories for git repositories.

    Provides functionality to find and analyze multiple git repositories
    within a directory structure, supporting multi-repository aggregation.

    Example:
        >>> scanner = RepositoryScanner()
        >>> results = list(scanner.scan_repositories(Path("/path/to/workspace")))
        >>> for result in results:
        ...     print(f"{result.name}: {result.total_commits} commits")
    """

    def __init__(self, options: ScanOptions | None = None):
        """
        Initialize the repository scanner.

        Args:
            options: Scanning configuration options.
        """
        self.options = options or ScanOptions()
        self._summary = ScanSummary()

    @property
    def summary(self) -> ScanSummary:
        """Get the current scan summary."""
        return self._summary

    def scan_repositories(
        self,
        root_path: Path,
        progress_callback: callable | None = None,
    ) -> Iterator[RepositoryScanResult]:
        """
        Scan a directory tree for git repositories.

        Args:
            root_path: Root directory to start scanning.
            progress_callback: Optional callback for progress updates.

        Yields:
            RepositoryScanResult for each found repository.

        Raises:
            ScanAbortedError: If scanning is aborted via callback.
        """
        self._summary = ScanSummary()
        root_path = root_path.resolve()

        if not root_path.exists():
            self._summary.errors.append(f"Path does not exist: {root_path}")
            return

        if not root_path.is_dir():
            self._summary.errors.append(f"Path is not a directory: {root_path}")
            return

        # Check if root itself is a git repo
        if self._is_git_repository(root_path):
            result = self._scan_single_repository(root_path)
            yield result
            self._summary.scanned_paths.append(root_path)
            return

        # Walk directory tree
        yield from self._scan_directory_recursive(root_path, 0, progress_callback)

    def _scan_directory_recursive(
        self,
        path: Path,
        current_depth: int,
        progress_callback: callable | None = None,
    ) -> Iterator[RepositoryScanResult]:
        """
        Recursively scan a directory for git repositories.

        Args:
            path: Directory to scan.
            current_depth: Current recursion depth.
            progress_callback: Optional progress callback.

        Yields:
            RepositoryScanResult for each found repository.
        """
        if current_depth > self.options.max_depth:
            return

        # Check for abort
        if progress_callback and progress_callback(current_depth, path):
            raise ScanAbortedError("Scanning aborted")

        try:
            entries = list(path.iterdir())
        except PermissionError:
            self._summary.errors.append(f"Permission denied: {path}")
            return
        except OSError as e:
            self._summary.errors.append(f"Error scanning {path}: {e}")
            return

        for entry in entries:
            # Skip hidden directories if not included
            if not self.options.include_hidden and entry.name.startswith("."):
                continue

            # Skip excluded patterns
            if self._matches_exclude_pattern(entry.name):
                continue

            # Skip non-directories
            if not entry.is_dir():
                continue

            # Check if it's a symlink and whether to follow
            if entry.is_symlink() and not self.options.follow_symlinks:
                continue

            self._summary.scanned_paths.append(entry)

            # Check if this is a git repository
            if self._is_git_repository(entry):
                result = self._scan_single_repository(entry)
                yield result

                # Don't recurse into git repositories (they contain .git)
                continue

            # Recurse into subdirectory
            if entry.is_dir():
                yield from self._scan_directory_recursive(
                    entry, current_depth + 1, progress_callback
                )

    def _is_git_repository(self, path: Path) -> bool:
        """
        Check if a path is a git repository.

        Args:
            path: Path to check.

        Returns:
            True if path is a git repository.
        """
        git_dir = path / GIT_DIR

        # Check for regular .git directory
        if git_dir.is_dir():
            return True

        # Check for .git file (submodule or worktree reference)
        git_file = path / ".git"
        if git_file.is_file():
            return True

        # Check if it's a bare repository using git commands
        return self._check_with_git_command(path)

    def _check_with_git_command(self, path: Path) -> bool:
        """
        Check if path is a git repository using git command.

        Args:
            path: Path to check.

        Returns:
            True if git command confirms it's a repository.
        """
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--git-dir"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=5,
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, OSError):
            return False

    def _scan_single_repository(self, path: Path) -> RepositoryScanResult:
        """
        Scan a single git repository.

        Args:
            path: Path to the repository.

        Returns:
            RepositoryScanResult with repository information.
        """
        self._summary.total_found += 1

        result = RepositoryScanResult(
            path=path,
            name=path.name,
            is_valid=True,
        )

        try:
            # Get current branch
            branch = self._get_current_branch(path)
            result.current_branch = branch

            # Get commit count
            commit_count = self._get_commit_count(path)
            result.total_commits = commit_count
            result.has_commits = commit_count > 0

            if result.has_commits:
                self._summary.repositories_with_commits += 1
                self._summary.total_commits += commit_count

            self._summary.valid_repositories += 1

        except Exception as e:
            result.is_valid = False
            result.error_message = str(e)
            self._summary.errors.append(f"{path}: {e}")

        return result

    def _get_current_branch(self, path: Path) -> str | None:
        """
        Get the current branch of a repository.

        Args:
            path: Repository path.

        Returns:
            Current branch name, or None if detached HEAD.
        """
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (subprocess.SubprocessError, OSError):
            pass
        return None

    def _get_commit_count(self, path: Path) -> int:
        """
        Get the total commit count of a repository.

        Args:
            path: Repository path.

        Returns:
            Number of commits in the repository.
        """
        try:
            result = subprocess.run(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                return int(result.stdout.strip())
        except (subprocess.SubprocessError, OSError, ValueError):
            pass
        return 0

    def _matches_exclude_pattern(self, name: str) -> bool:
        """
        Check if a name matches any exclude pattern.

        Args:
            name: Directory or file name.

        Returns:
            True if name matches an exclude pattern.
        """
        import fnmatch

        for pattern in self.options.exclude_patterns:
            if fnmatch.fnmatch(name, pattern):
                return True
        return False


def scan_for_repositories(
    root_path: Path,
    max_depth: int = 3,
    exclude_patterns: set[str] | None = None,
) -> list[RepositoryScanResult]:
    """
    Convenience function to scan for repositories.

    Args:
        root_path: Root directory to scan.
        max_depth: Maximum recursion depth.
        exclude_patterns: Patterns to exclude (e.g., {"node_modules", ".venv"}).

    Returns:
        List of RepositoryScanResult objects.
    """
    options = ScanOptions(
        max_depth=max_depth,
        exclude_patterns=exclude_patterns or set(),
    )
    scanner = RepositoryScanner(options)
    return list(scanner.scan_repositories(root_path))


def find_immediate_repositories(
    root_path: Path,
    include_hidden: bool = False,
) -> list[RepositoryScanResult]:
    """
    Find immediate child repositories (depth=1 only).

    Args:
        root_path: Root directory to scan.
        include_hidden: Whether to include hidden directories.

    Returns:
        List of RepositoryScanResult for immediate children.
    """
    options = ScanOptions(
        max_depth=1,
        include_hidden=include_hidden,
        exclude_patterns={"node_modules", ".venv", "venv", "__pycache__"},
    )
    scanner = RepositoryScanner(options)
    return list(scanner.scan_repositories(root_path))
