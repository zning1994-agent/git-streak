"""
Git repository management for git-streak.

This module provides the Repository class that encapsulates git repository
initialization, path validation, and repository operations.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from datetime import datetime


# Default git directory name
GIT_DIR = ".git"


class RepositoryError(Exception):
    """Base exception for repository-related errors."""
    pass


class NotARepositoryError(RepositoryError):
    """Raised when the path is not a valid git repository."""
    pass


class InvalidPathError(RepositoryError):
    """Raised when the provided path is invalid."""
    pass


@dataclass
class RepositoryInfo:
    """Information about a git repository."""

    path: Path
    root: Path
    git_dir: Path
    is_bare: bool
    has_commits: bool
    branch: str | None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "path": str(self.path),
            "root": str(self.root),
            "git_dir": str(self.git_dir),
            "is_bare": self.is_bare,
            "has_commits": self.has_commits,
            "branch": self.branch,
        }


class Repository:
    """
    Encapsulates a git repository with initialization and validation.

    This class provides a clean interface for working with git repositories,
    handling path resolution, validation, and common repository operations.

    Example:
        >>> repo = Repository()  # Uses current working directory
        >>> repo = Repository("/path/to/project")
        >>> if repo.is_valid():
        ...     print(f"Working on {repo.info.branch}")
    """

    def __init__(
        self,
        path: str | Path | None = None,
        auto_validate: bool = True,
    ):
        """
        Initialize a Repository instance.

        Args:
            path: Path to the repository root or any subdirectory.
                  Defaults to current working directory.
            auto_validate: If True, validate the path immediately.
                          Set to False for lazy validation.

        Raises:
            InvalidPathError: If the path does not exist.
            NotARepositoryError: If auto_validate is True and path is not a git repo.
        """
        self._path: Path | None = None
        self._root: Path | None = None
        self._git_dir: Path | None = None
        self._is_bare: bool = False
        self._validated: bool = False

        self._set_path(path)

        if auto_validate:
            self.validate()

    def _set_path(self, path: str | Path | None) -> None:
        """
        Set and resolve the repository path.

        Args:
            path: Path to set, or None for cwd.

        Raises:
            InvalidPathError: If path does not exist.
        """
        if path is None:
            self._path = Path.cwd()
        else:
            resolved = Path(path).resolve()
            if not resolved.exists():
                raise InvalidPathError(f"Path does not exist: {path}")
            self._path = resolved

    @property
    def path(self) -> Path:
        """Get the resolved repository path."""
        return self._path

    @property
    def root(self) -> Path:
        """
        Get the repository root (where .git directory is located).

        Raises:
            NotARepositoryError: If repository has not been validated.
        """
        if not self._validated:
            raise RepositoryError("Repository not validated. Call validate() first.")
        return self._root

    @property
    def git_dir(self) -> Path:
        """
        Get the .git directory path.

        Raises:
            NotARepositoryError: If repository has not been validated.
        """
        if not self._validated:
            raise RepositoryError("Repository not validated. Call validate() first.")
        return self._git_dir

    @property
    def is_bare(self) -> bool:
        """Check if this is a bare repository."""
        if not self._validated:
            raise RepositoryError("Repository not validated. Call validate() first.")
        return self._is_bare

    @property
    def is_valid(self) -> bool:
        """Check if the repository is valid (has been validated successfully)."""
        return self._validated

    def validate(self) -> "Repository":
        """
        Validate that the path points to a valid git repository.

        This method traverses up the directory tree to find the .git directory
        or detect a bare repository.

        Returns:
            Self for method chaining.

        Raises:
            NotARepositoryError: If no git repository is found.
        """
        current = self._path

        while True:
            git_dir = current / GIT_DIR

            if git_dir.is_dir():
                # Regular repository with .git directory
                self._root = current
                self._git_dir = git_dir
                self._is_bare = False
                self._validated = True
                return self

            # Check for bare repository (gitDir in config)
            gitfile = current / ".git"
            if gitfile.is_file():
                # Bare repository with .git as a file pointing to actual dir
                try:
                    content = gitfile.read_text(encoding="utf-8").strip()
                    if content.startswith("gitdir: "):
                        actual_git_dir = Path(content[8:])
                        if actual_git_dir.is_absolute():
                            self._git_dir = actual_git_dir
                        else:
                            self._git_dir = current / actual_git_dir
                        self._root = current
                        self._is_bare = False
                        self._validated = True
                        return self
                except (OSError, UnicodeDecodeError):
                    pass

            # Move to parent directory
            parent = current.parent
            if parent == current:
                # Reached filesystem root
                break
            current = parent

        # Check if the path itself could be a bare repo (no .git dir but is a repo)
        if self._is_git_repo(self._path):
            self._root = self._path
            self._git_dir = self._path
            self._is_bare = True
            self._validated = True
            return self

        raise NotARepositoryError(
            f"Not a git repository: {self._path}\n"
            "Make sure you're in a git repository or provide a valid path."
        )

    def _is_git_repo(self, path: Path) -> bool:
        """
        Check if a path is a git repository using git commands.

        Args:
            path: Path to check.

        Returns:
            True if the path is a valid git repository.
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

    def validate_path(self, path: str | Path) -> Path:
        """
        Validate that a path is within this repository.

        Args:
            path: Path to validate.

        Returns:
            Resolved Path object.

        Raises:
            ValueError: If path is outside the repository.
        """
        if not self._validated:
            raise RepositoryError("Repository not validated. Call validate() first.")

        resolved = Path(path).resolve()

        try:
            resolved.relative_to(self._root)
        except ValueError:
            raise ValueError(
                f"Path '{path}' is outside the repository root '{self._root}'"
            )

        return resolved

    def get_info(self) -> RepositoryInfo:
        """
        Get information about the repository.

        Returns:
            RepositoryInfo object with repository metadata.

        Raises:
            NotARepositoryError: If repository is not valid.
        """
        if not self._validated:
            raise RepositoryError("Repository not validated. Call validate() first.")

        branch = None
        has_commits = False

        try:
            # Get current branch
            result = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=self._root,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                branch = result.stdout.strip()

            # Check if repository has any commits
            result = subprocess.run(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=self._root,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                count = result.stdout.strip()
                has_commits = count != "0"
        except (subprocess.SubprocessError, OSError):
            pass

        return RepositoryInfo(
            path=self._path,
            root=self._root,
            git_dir=self._git_dir,
            is_bare=self._is_bare,
            has_commits=has_commits,
            branch=branch,
        )

    @property
    def info(self) -> RepositoryInfo:
        """
        Get repository information (convenience property).

        Returns:
            RepositoryInfo object.

        Raises:
            NotARepositoryError: If repository is not valid.
        """
        return self.get_info()

    def get_config_value(self, key: str) -> str | None:
        """
        Get a git config value from the repository.

        Args:
            key: Config key (e.g., "user.name", "remote.origin.url").

        Returns:
            Config value, or None if not set.
        """
        if not self._validated:
            raise RepositoryError("Repository not validated. Call validate() first.")

        try:
            result = subprocess.run(
                ["git", "config", "--get", key],
                cwd=self._root,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (subprocess.SubprocessError, OSError):
            pass

        return None

    def get_remote_url(self, remote: str = "origin") -> str | None:
        """
        Get the URL for a remote.

        Args:
            remote: Remote name (default: "origin").

        Returns:
            Remote URL, or None if not found.
        """
        return self.get_config_value(f"remote.{remote}.url")

    def has_remote(self, remote: str = "origin") -> bool:
        """
        Check if a remote exists.

        Args:
            remote: Remote name (default: "origin").

        Returns:
            True if remote exists.
        """
        return self.get_remote_url(remote) is not None

    def __repr__(self) -> str:
        """Return string representation of the repository."""
        if self._validated:
            return f"Repository(path={self._path!r}, root={self._root!r}, valid={self._validated})"
        return f"Repository(path={self._path!r}, valid={self._validated})"

    def __str__(self) -> str:
        """Return user-friendly string representation."""
        if self._validated:
            return f"Git repository at {self._root}"
        return f"Git repository path: {self._path}"


def get_repository(
    path: str | Path | None = None,
    auto_validate: bool = True,
) -> Repository:
    """
    Factory function to create a Repository instance.

    Args:
        path: Path to the repository (defaults to cwd).
        auto_validate: Whether to validate immediately.

    Returns:
        Repository instance.

    Raises:
        NotARepositoryError: If path is not a valid git repository.
        InvalidPathError: If path does not exist.
    """
    return Repository(path, auto_validate=auto_validate)


def is_git_repository(path: str | Path) -> bool:
    """
    Check if a path is a valid git repository.

    Args:
        path: Path to check.

    Returns:
        True if the path is a git repository.
    """
    try:
        repo = Repository(path, auto_validate=False)
        repo.validate()
        return True
    except RepositoryError:
        return False


def find_repository_root(start_path: str | Path | None = None) -> Path | None:
    """
    Find the root of a git repository from a starting path.

    Args:
        start_path: Starting path for search (defaults to cwd).

    Returns:
        Path to repository root, or None if not found.
    """
    try:
        repo = Repository(start_path, auto_validate=True)
        return repo.root
    except RepositoryError:
        return None
