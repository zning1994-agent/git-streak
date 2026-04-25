"""Analyze local Git repository commit history."""

import os
from datetime import date
from pathlib import Path

from git import InvalidGitRepositoryError, Repo


class GitError(Exception):
    """Raised when git repo cannot be accessed."""


def get_commit_dates(repo_path: str | Path | None = None) -> list[date]:
    """Get all commit dates from a Git repository.

    Args:
        repo_path: Path to the git repo. Defaults to current directory.

    Returns:
        List of dates (one per commit), ordered oldest to newest.

    Raises:
        GitError: If the path is not a valid git repository.
    """
    try:
        if repo_path is None:
            repo = Repo(search_parent_directories=True)
        else:
            repo = Repo(repo_path)
    except InvalidGitRepositoryError:
        raise GitError(
            f"Not a git repository: {repo_path or os.getcwd()}\n"
            "Run this command inside a git repo or use --repo <path>."
        )

    dates = []
    for commit in repo.iter_commits():
        # Commit author date is more reliable than commit date
        d = date.fromtimestamp(commit.authored_date)
        dates.append(d)

    return dates


def get_repo_name(repo_path: str | Path | None = None) -> str:
    """Get the repository name from the path."""
    if repo_path is None:
        repo_path = Path.cwd()
    else:
        repo_path = Path(repo_path)

    return repo_path.resolve().name


def is_git_repo(repo_path: str | Path | None = None) -> bool:
    """Check if the given path is a valid git repository."""
    try:
        if repo_path is None:
            Repo(search_parent_directories=True)
        else:
            Repo(repo_path)
        return True
    except InvalidGitRepositoryError:
        return False
