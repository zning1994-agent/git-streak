"""
git-streak - Git contribution streak tracker.

A lightweight Python CLI tool for analyzing local git repository commit history
and calculating GitHub-style contribution statistics.
"""

__version__ = "0.1.0"
__author__ = "git-streak contributors"

# Configuration module
from git_streak.config import (
    CONFIG_FILE_NAMES,
    ConfigLoader,
    ConfigModel,
    get_config_search_paths,
    load_config,
    search_config_file,
)

# Repository module
from git_streak.repository import (
    GIT_DIR,
    InvalidPathError,
    NotARepositoryError,
    Repository,
    RepositoryError,
    RepositoryInfo,
    find_repository_root,
    get_repository,
    is_git_repository,
)

# History module
from git_streak.history import (
    Author,
    BranchFilter,
    Commit,
    CommitOrder,
    CommitStats,
    CommitHistoryParser,
)

# Streak module
from git_streak.streak import (
    DailyCommit,
    StreakCalculator,
    StreakInfo,
    StreakStats,
)

# Formatter module
from git_streak.formatter import (
    BaseFormatter,
    ConsoleFormatter,
    CSVFormatter,
    FormatterOptions,
    JsonFormatter,
    MarkdownFormatter,
    OutputFormat,
    RichFormatter,
    TextFormatter,
    YAMLFormatter,
    get_formatter,
)

# Scanner module
from git_streak.scanner import (
    RepositoryScanResult,
    RepositoryScanner,
    ScanAbortedError,
    ScanError,
    ScanOptions,
    ScanSummary,
    find_immediate_repositories,
    scan_for_repositories,
)

# Aggregator module
from git_streak.aggregator import (
    AggregatedStats,
    RepoStats,
    StatsAggregator,
    aggregate_repositories,
)

# CLI module
from git_streak.cli import cli

__all__ = [
    # Configuration
    "CONFIG_FILE_NAMES",
    "ConfigLoader",
    "ConfigModel",
    "get_config_search_paths",
    "load_config",
    "search_config_file",
    # Repository
    "GIT_DIR",
    "InvalidPathError",
    "NotARepositoryError",
    "Repository",
    "RepositoryError",
    "RepositoryInfo",
    "find_repository_root",
    "get_repository",
    "is_git_repository",
    # History
    "Author",
    "BranchFilter",
    "Commit",
    "CommitOrder",
    "CommitStats",
    "CommitHistoryParser",
    # Streak
    "DailyCommit",
    "StreakCalculator",
    "StreakInfo",
    "StreakStats",
    # Formatter
    "BaseFormatter",
    "ConsoleFormatter",
    "CSVFormatter",
    "FormatterOptions",
    "JsonFormatter",
    "MarkdownFormatter",
    "OutputFormat",
    "RichFormatter",
    "TextFormatter",
    "YAMLFormatter",
    "get_formatter",
    # Scanner
    "RepositoryScanResult",
    "RepositoryScanner",
    "ScanAbortedError",
    "ScanError",
    "ScanOptions",
    "ScanSummary",
    "find_immediate_repositories",
    "scan_for_repositories",
    # Aggregator
    "AggregatedStats",
    "RepoStats",
    "StatsAggregator",
    "aggregate_repositories",
    # CLI
    "cli",
]


def main() -> None:
    """Entry point for the CLI."""
    cli()
