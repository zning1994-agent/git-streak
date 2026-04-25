"""
CLI module for git-streak.

This module provides the command-line interface for the git-streak tool
using the Click library.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import click
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from git_streak.aggregator import AggregatedStats, StatsAggregator, aggregate_repositories
from git_streak.config import ConfigLoader, search_config_file
from git_streak.formatter import (
    FormatterOptions,
    OutputFormat,
    format_aggregated_stats,
    get_formatter,
)
from git_streak.history import CommitHistoryParser
from git_streak.repository import (
    NotARepositoryError,
    Repository,
    RepositoryError,
    get_repository,
)
from git_streak.scanner import RepositoryScanner, ScanOptions, ScanAbortedError, ScanError, find_immediate_repositories
from git_streak.streak import StreakCalculator, StreakStats

# Console for rich output
console = Console()


def resolve_output_format(format_str: str | None) -> OutputFormat:
    """
    Resolve format string to OutputFormat enum.

    Args:
        format_str: Format string from CLI.

    Returns:
        OutputFormat enum value.

    Raises:
        click.BadParameter: If format is invalid.
    """
    if format_str is None:
        return OutputFormat.RICH  # Default to Rich for terminal

    format_map = {
        "console": OutputFormat.CONSOLE,
        "text": OutputFormat.TEXT,
        "json": OutputFormat.JSON,
        "yaml": OutputFormat.YAML,
        "yml": OutputFormat.YAML,
        "markdown": OutputFormat.MARKDOWN,
        "md": OutputFormat.MARKDOWN,
        "csv": OutputFormat.CSV,
        "rich": OutputFormat.RICH,
    }

    format_lower = format_str.lower()
    if format_lower not in format_map:
        valid_formats = ", ".join(sorted(format_map.keys()))
        raise click.BadParameter(
            f"Invalid format '{format_str}'. Valid formats: {valid_formats}"
        )

    return format_map[format_lower]


def resolve_repository_path(
    ctx: click.Context,
    param: click.Parameter,
    value: str | None,
) -> Path | None:
    """
    Resolve and validate repository path.

    Args:
        ctx: Click context.
        param: Click parameter.
        value: Path value from CLI.

    Returns:
        Resolved Path or None.

    Raises:
        click.BadParameter: If path is not a valid git repository.
    """
    if value is None:
        return Path.cwd()

    path = Path(value).resolve()

    if not path.exists():
        raise click.BadParameter(f"Path does not exist: {path}")

    if not path.is_dir():
        raise click.BadParameter(f"Path is not a directory: {path}")

    if not (path / ".git").exists():
        raise click.BadParameter(
            f"Path is not a git repository: {path}\n"
            "Please provide a path to a valid git repository."
        )

    return path


def resolve_days_range(
    ctx: click.Context,
    param: click.Parameter,
    value: int | None,
) -> int | None:
    """
    Resolve and validate days range.

    Args:
        ctx: Click context.
        param: Click parameter.
        value: Days value from CLI.

    Returns:
        Validated days value or None.

    Raises:
        click.BadParameter: If value is invalid.
    """
    if value is None:
        return None

    if value < 1:
        raise click.BadParameter("Days must be a positive integer")

    if value > 3650:  # ~10 years
        raise click.BadParameter("Days cannot exceed 3650 (10 years)")

    return value


@click.group()
@click.version_option(version="0.1.0", prog_name="git-streak")
def cli() -> None:
    """
    Git contribution streak tracker.

    Analyze local git repository commit history and calculate
    GitHub-style contribution statistics.
    """
    pass


@cli.command()
@click.argument(
    "path",
    required=False,
    default=None,
    envvar="GIT_STREAK_PATH",
    callback=resolve_repository_path,
    help="Path to git repository (default: current directory)",
)
@click.option(
    "-f",
    "--format",
    "output_format",
    type=str,
    default=None,
    help="Output format: console, text, json, yaml, markdown, csv, rich (default: rich)",
)
@click.option(
    "-d",
    "--days",
    "days_range",
    type=int,
    default=None,
    callback=resolve_days_range,
    help="Number of days to analyze (default: 365)",
)
@click.option(
    "--show-weekly",
    is_flag=True,
    default=False,
    help="Show weekly activity breakdown",
)
@click.option(
    "--show-hourly",
    is_flag=True,
    default=False,
    help="Show hourly activity breakdown",
)
@click.option(
    "--show-authors",
    is_flag=True,
    default=False,
    help="Show author contributions",
)
@click.option(
    "--show-calendar",
    is_flag=True,
    default=False,
    help="Show contribution calendar",
)
@click.option(
    "--show-details",
    is_flag=True,
    default=False,
    help="Show all details (weekly, hourly, authors, calendar)",
)
@click.option(
    "--exclude-branch",
    "exclude_branches",
    multiple=True,
    type=str,
    help="Exclude branch from analysis (can be specified multiple times)",
)
@click.option(
    "--exclude-path",
    "exclude_paths",
    multiple=True,
    type=str,
    help="Exclude path from analysis (can be specified multiple times)",
)
@click.option(
    "--compact",
    is_flag=True,
    default=False,
    help="Compact output (less whitespace)",
)
@click.option(
    "--config",
    "config_path",
    type=click.Path(exists=True, file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help="Path to configuration file",
)
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    default=False,
    help="Verbose output (show progress)",
)
@click.option(
    "--no-color",
    is_flag=True,
    default=False,
    help="Disable colored output",
)
@click.option(
    "--all",
    "scan_all",
    is_flag=True,
    default=False,
    help="Scan all subdirectories for git repositories and aggregate stats",
)
@click.option(
    "--max-depth",
    type=int,
    default=3,
    help="Maximum directory depth when scanning with --all (default: 3)",
)
@click.option(
    "--exclude-repo",
    "exclude_repos",
    multiple=True,
    type=str,
    help="Exclude repository by name pattern (can be specified multiple times)",
)
def stats(
    path: Path | None,
    output_format: str | None,
    days_range: int | None,
    show_weekly: bool,
    show_hourly: bool,
    show_authors: bool,
    show_details: bool,
    exclude_branches: tuple[str, ...],
    exclude_paths: tuple[str, ...],
    compact: bool,
    config_path: Path | None,
    verbose: bool,
    no_color: bool,
    scan_all: bool,
    max_depth: int,
    exclude_repos: tuple[str, ...],
) -> None:
    """
    Show git contribution streak statistics.

    Analyze commit history and display contribution statistics
    including current streak, longest streak, and activity patterns.

    Examples:

      git-streak stats

      git-streak stats /path/to/repo

      git-streak stats -f json --show-details

      git-streak stats --days 30 --show-authors
    """
    try:
        # Resolve path
        repo_path = path or Path.cwd()

        # Handle --all (multi-repository) mode
        if scan_all:
            if verbose:
                console.print(f"[dim]Scanning for git repositories under: {repo_path}[/dim]")

            # Load configuration
            config_loader = ConfigLoader(config_path)
            if config_path:
                config = config_loader.load(config_path)
            else:
                config = config_loader.load()

            # Merge CLI options with config
            final_days = days_range if days_range is not None else config.days_range
            final_branches = exclude_branches if exclude_branches else tuple(config.exclude_branches)
            final_paths = exclude_paths if exclude_paths else tuple(config.exclude_paths)
            final_format = output_format or config.default_format

            # Resolve output format
            fmt = resolve_output_format(final_format)

            # Handle color settings
            if no_color or config.no_color:
                import os
                os.environ["NO_COLOR"] = "1"

            # Create exclude patterns
            exclude_patterns = set(config.exclude_patterns) if hasattr(config, 'exclude_patterns') else set()
            exclude_patterns.update(exclude_repos)

            # Create aggregator
            aggregator = StatsAggregator(
                exclude_patterns=exclude_patterns,
                max_depth=max_depth,
            )

            # Progress callback
            def progress_callback(current: int, total: int, repo_name: str) -> None:
                if verbose:
                    console.print(f"[dim]Processing {current}/{total}: {repo_name}[/dim]")

            # Aggregate statistics
            aggregated = aggregator.aggregate(
                root_path=repo_path,
                days_range=final_days,
                exclude_branches=set(final_branches),
                exclude_paths=set(final_paths),
                verbose=verbose,
                progress_callback=progress_callback,
            )

            # Format and output
            if verbose:
                console.print("[dim]Formatting output...[/dim]")

            output = format_aggregated_stats(aggregated, fmt)

            if fmt == OutputFormat.RICH:
                console.print(output)
            else:
                click.echo(output)

            if verbose:
                console.print("[dim]Done![/dim]")

            return

        # Single repository mode (original logic)
        if verbose:
            console.print(f"[dim]Analyzing repository: {repo_path}[/dim]")

        # Load configuration
        config_loader = ConfigLoader(config_path)
        if config_path:
            config = config_loader.load(config_path)
        else:
            config = config_loader.load()

        # Merge CLI options with config
        final_days = days_range if days_range is not None else config.days_range
        final_branches = exclude_branches if exclude_branches else tuple(config.exclude_branches)
        final_paths = exclude_paths if exclude_paths else tuple(config.exclude_paths)
        final_format = output_format or config.default_format

        # Resolve output format
        fmt = resolve_output_format(final_format)

        # Handle color settings
        if no_color or config.no_color:
            import os

            os.environ["NO_COLOR"] = "1"

        # Initialize repository
        repo = Repository(repo_path)

        # Initialize parser
        parser = CommitHistoryParser(
            repo_path=repo_path,
            exclude_branches=set(final_branches),
            exclude_paths=set(final_paths),
        )

        if verbose:
            console.print("[dim]Parsing commit history...[/dim]")

        # Parse commits
        commits = parser.parse_commits()

        if verbose:
            console.print(f"[dim]Found {len(commits)} commits[/dim]")

        if not commits:
            if fmt == OutputFormat.RICH:
                console.print(
                    Panel(
                        Text("No commits found in the repository.", style="yellow"),
                        title="[bold]Git Streak[/bold]",
                        border_style="yellow",
                    )
                )
            else:
                formatter = get_formatter(fmt)
                stats_obj = StreakStats()
                print(formatter.format(stats_obj))
            return

        # Calculate statistics
        calculator = StreakCalculator(parser)

        if verbose:
            console.print("[dim]Calculating statistics...[/dim]")

        stats_obj = calculator.calculate(
            commits=commits,
            today=datetime.now(timezone.utc),
            calendar_days=final_days,
        )

        # Build formatter options
        formatter_options = FormatterOptions(
            show_details=show_details,
            show_weekly_stats=show_weekly or show_details,
            show_hourly_stats=show_hourly or show_details,
            show_authors=show_authors or show_details,
            show_calendar=show_details,
            compact=compact,
        )

        # Get formatter and format output
        formatter = get_formatter(fmt, formatter_options)
        output = formatter.format(stats_obj)

        # Print output
        if fmt == OutputFormat.RICH:
            console.print(output)
        else:
            click.echo(output)

        if verbose:
            console.print("[dim]Done![/dim]")

    except NotARepositoryError as e:
        console.print(f"[bold red]Error:[/bold red] {e}", err=True)
        sys.exit(1)
    except RepositoryError as e:
        console.print(f"[bold red]Error:[/bold red] {e}", err=True)
        sys.exit(1)
    except ScannerError as e:
        console.print(f"[bold red]Scan Error:[/bold red] {e}", err=True)
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error:[/bold red] {e}", err=True)
        if verbose:
            import traceback

            console.print(f"[dim]{traceback.format_exc()}[/dim]", err=True)
        sys.exit(1)


@cli.command()
@click.argument(
    "path",
    required=False,
    default=None,
    callback=resolve_repository_path,
    help="Path to git repository (default: current directory)",
)
def info(path: Path | None) -> None:
    """
    Show information about the git repository.

    Display repository details including name, branch, and commit count.

    Examples:

      git-streak info

      git-streak info /path/to/repo
    """
    try:
        repo_path = path or Path.cwd()
        repo = Repository(repo_path)

        info_data = repo.get_info()

        if info_data.is_empty:
            console.print("[yellow]Repository appears to be empty (no commits)[/yellow]")
            return

        # Display repository info using Rich panels
        repo_name = repo_path.name

        lines = [
            f"[cyan]Repository:[/cyan] {repo_name}",
            f"[cyan]Path:[/cyan] {repo_path}",
            f"[cyan]Current Branch:[/cyan] {info_data.current_branch}",
            f"[cyan]Total Commits:[/cyan] {info_data.total_commits}",
        ]

        if info_data.first_commit_date:
            lines.append(
                f"[cyan]First Commit:[/cyan] {info_data.first_commit_date.strftime('%Y-%m-%d')}"
            )
        if info_data.last_commit_date:
            lines.append(
                f"[cyan]Last Commit:[/cyan] {info_data.last_commit_date.strftime('%Y-%m-%d')}"
            )

        content = Text("\n".join(lines))
        console.print(
            Panel(
                content,
                title=f"[bold cyan]Repository Info[/bold cyan]",
                border_style="cyan",
            )
        )

    except NotARepositoryError as e:
        console.print(f"[bold red]Error:[/bold red] {e}", err=True)
        sys.exit(1)
    except RepositoryError as e:
        console.print(f"[bold red]Error:[/bold red] {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--global",
    "is_global",
    is_flag=True,
    default=False,
    help="Show global configuration path",
)
def config(is_global: bool) -> None:
    """
    Show git-streak configuration information.

    Display where git-streak looks for configuration files
    and the current configuration settings.

    Examples:

      git-streak config

      git-streak config --global
    """
    from git_streak import CONFIG_FILE_NAMES

    lines = [
        "[bold cyan]Configuration Files:[/bold cyan]",
    ]

    for name in CONFIG_FILE_NAMES:
        lines.append(f"  - {name}")

    lines.append("")
    lines.append("[bold cyan]Search Locations:[/bold cyan]")
    lines.append("  1. Explicit path (--config option)")
    lines.append("  2. Current directory")
    lines.append("  3. Parent directories (up to root)")
    lines.append("  4. Home directory")

    # Check for config file in current directory
    config_file = search_config_file()
    if config_file:
        lines.append("")
        lines.append(f"[bold green]Found config file:[/bold green] {config_file}")
    else:
        lines.append("")
        lines.append("[dim]No configuration file found in search path[/dim]")

    content = Text("\n".join(lines))
    console.print(
        Panel(
            content,
            title="[bold cyan]Git Streak Configuration[/bold cyan]",
            border_style="cyan",
        )
    )


@cli.command()
def completion() -> None:
    """
    Show shell completion setup instructions.

    Display instructions for enabling shell tab completion
    for git-streak commands.

    Examples:

      git-streak completion
    """
    instructions = """
[bold cyan]Shell Completion Setup[/bold cyan]

To enable tab completion for git-streak, add the following to your shell RC file:

[yellow]Bash:[/yellow]
  eval "$(_GIT_STREAK_COMPLETE=bash_source git-streak)"

[yellow]Zsh:[/yellow]
  eval "$(_GIT_STREAK_COMPLETE=zsh_source git-streak)"

[yellow]Fish:[/yellow]
  eval (env _GIT_STREAK_COMPLETE=fish_source git-streak)

For permanent installation, add the eval line to your shell configuration file:

  Bash: ~/.bashrc or ~/.bash_profile
  Zsh:  ~/.zshrc
  Fish: ~/.config/fish/config.fish
"""

    console.print(Panel(Text(instructions, style="white"), border_style="cyan"))


def main() -> None:
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
