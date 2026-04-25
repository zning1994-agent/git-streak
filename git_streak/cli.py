"""Click CLI for git-streak."""

import os
import sys
from datetime import date
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from git_streak import __version__
from git_streak.analyzer import GitError, get_commit_dates, get_repo_name
from git_streak.stats import calculate_streaks

console = Console()


@click.command()
@click.option(
    "--repo",
    "-r",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help="Path to the git repository (default: current directory).",
)
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format.",
)
@click.option(
    "--no-color",
    is_flag=True,
    help="Disable colored output.",
)
@click.version_option(version=__version__)
def cli(repo: Path | None, output_format: str, no_color: bool) -> None:
    """Show your Git commit streak for a local repository.

    Analyzes commit history and displays current streak, longest streak,
    and commit statistics.
    """
    if no_color:
        console.options.color_system = None

    repo_path = repo or Path.cwd()

    try:
        commit_dates = get_commit_dates(repo_path)
        repo_name = get_repo_name(repo_path)
        stats = calculate_streaks(commit_dates)

        if output_format == "json":
            output_json(stats, repo_name)
        else:
            output_text(stats, repo_name)

    except GitError as e:
        console.print(f"[bold red]Error:[/bold red] {e}", err=True)
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error:[/bold red] {e}", err=True)
        sys.exit(1)


def _streak_color(streak: int) -> str:
    """Return color based on streak length."""
    if streak == 0:
        return "dim"
    elif streak < 7:
        return "yellow"
    elif streak < 30:
        return "green"
    elif streak < 100:
        return "cyan"
    else:
        return "magenta"


def _format_date(d: date | None) -> str:
    """Format date for display."""
    if d is None:
        return "—"
    return d.strftime("%Y-%m-%d")


def output_text(stats, repo_name: str) -> None:
    """Output streak stats in text format using Rich."""
    console.print(f"\n[bold blue]📊 Repo:[/bold blue] {repo_name}\n")

    # Streak summary panel
    streak_color = _streak_color(stats.current_streak)
    longest_color = _streak_color(stats.longest_streak)

    streak_str = f"[bold {streak_color}]{stats.current_streak}[/bold {streak_color}] day"
    if stats.current_streak != 1:
        streak_str += "s"
    if stats.current_streak_start:
        streak_str += f" (started {_format_date(stats.current_streak_start)})"

    longest_str = f"[bold {longest_color}]{stats.longest_streak}[/bold {longest_color}] days"
    if stats.longest_streak_start and stats.longest_streak_end:
        longest_str += (
            f" ({_format_date(stats.longest_streak_start)} → "
            f"{_format_date(stats.longest_streak_end)})"
        )

    # Main stats table
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Label", style="bold cyan")
    table.add_column("Value")

    table.add_row("🔥 Current Streak", streak_str)
    table.add_row("🏆 Longest Streak", longest_str)
    table.add_row("📝 Total Commits", f"[bold]{stats.total_commits:,}[/bold]")
    table.add_row(
        "📅 Last Commit",
        _format_date(stats.last_commit_date),
    )

    console.print(Panel(table, title="[bold]Streak Overview[/bold]", expand=False))
    console.print()

    # Period stats
    period_table = Table(show_header=True, header_style="bold", box=None)
    period_table.add_column("Period", style="cyan", width=20)
    period_table.add_column("Commits", justify="right", width=10)

    period_table.add_row("Today", f"[bold]{stats.commits_today}[/bold]")
    period_table.add_row("This Week", f"[bold]{stats.commits_this_week}[/bold]")
    period_table.add_row("This Month", f"[bold]{stats.commits_this_month}[/bold]")
    period_table.add_row("All Time", f"[bold]{stats.total_commits:,}[/bold]")

    console.print(
        Panel(period_table, title="[bold]Commit Counts[/bold]", expand=False)
    )

    # Motivation message
    console.print()
    if stats.current_streak == 0:
        console.print(
            "[yellow]⚠️  No commits found today. Make a commit to start a new streak![/yellow]"
        )
    elif stats.current_streak >= 30:
        console.print(
            "[bold magenta]🎉 Amazing! You're on a 30+ day streak![/bold magenta]"
        )
    elif stats.current_streak >= 7:
        console.print(
            "[bold green]💪 Great work! 7+ day streak![/bold green]"
        )


def output_json(stats, repo_name: str) -> None:
    """Output streak stats in JSON format."""
    import json

    output = {
        "repo": repo_name,
        "total_commits": stats.total_commits,
        "current_streak": stats.current_streak,
        "longest_streak": stats.longest_streak,
        "current_streak_start": _format_date(stats.current_streak_start),
        "longest_streak_start": _format_date(stats.longest_streak_start),
        "longest_streak_end": _format_date(stats.longest_streak_end),
        "commits_today": stats.commits_today,
        "commits_this_week": stats.commits_this_week,
        "commits_this_month": stats.commits_this_month,
        "first_commit_date": _format_date(stats.first_commit_date),
        "last_commit_date": _format_date(stats.last_commit_date),
    }
    console.print(json.dumps(output, indent=2))


if __name__ == "__main__":
    cli()
