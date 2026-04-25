"""
Rich-formatted output for git-streak.

This module provides a RichFormatter that creates visually appealing,
colorful terminal output using the Rich library's table and panel features.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from git_streak.formatter import BaseFormatter, FormatterOptions

if TYPE_CHECKING:
    from rich.console import Console
    from rich.table import Table

    from git_streak.streak import StreakStats


class RichFormatter(BaseFormatter):
    """
    Rich-formatted output with colored tables and panels.

    Uses the Rich library to create visually appealing terminal output
    with colors, tables, and panels for streak statistics.
    """

    def __init__(self, options: FormatterOptions | None = None):
        """
        Initialize the RichFormatter.

        Args:
            options: Formatter configuration options.
        """
        super().__init__(options)
        self._console: Console | None = None

    @property
    def console(self) -> Console:
        """
        Get or create a Rich Console instance.

        Returns:
            Rich Console configured for the output.
        """
        if self._console is None:
            from rich.console import Console

            self._console = Console(
                force_terminal=True,
                color_system="auto",
                legacy_windows=False,
            )
        return self._console

    def format(self, stats: StreakStats) -> str:
        """
        Format streak statistics using Rich's colorful output.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted string output.
        """
        from io import StringIO

        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table
        from rich.text import Text

        # Create a StringIO to capture output
        output = StringIO()
        console = Console(file=output, force_terminal=True, color_system="auto")

        # Title
        title = Text("Git Streak Statistics", style="bold cyan")
        console.print(title, justify="center")
        console.print()

        # Overview Table
        overview_table = self._create_overview_table(stats)
        console.print(overview_table)
        console.print()

        # Date Range Panel
        if stats.first_commit_date or stats.last_commit_date:
            date_panel = self._create_date_range_panel(stats)
            console.print(date_panel)
            console.print()

        # Weekly Stats Table
        if self.options.show_weekly_stats and stats.weekly_stats:
            weekly_table = self._create_weekly_stats_table(stats)
            console.print(weekly_table)
            console.print()

        # Hourly Stats Table
        if self.options.show_hourly_stats and stats.hourly_stats:
            hourly_table = self._create_hourly_stats_table(stats)
            console.print(hourly_table)
            console.print()

        # Authors Table
        if self.options.show_authors and stats.author_commits:
            authors_table = self._create_authors_table(stats)
            console.print(authors_table)
            console.print()

        # Contribution Calendar
        if self.options.show_calendar and stats.contribution_calendar:
            calendar_panel = self._create_contribution_calendar_panel(stats)
            console.print(calendar_panel)
            console.print()

        # Get the output
        result = output.getvalue()
        output.close()
        return result

    def _create_overview_table(self, stats: StreakStats) -> Table:
        """
        Create the main overview statistics table.

        Args:
            stats: StreakStats to format.

        Returns:
            Rich Table with core statistics.
        """
        from rich.table import Table
        from rich.text import Text

        table = Table(
            title="[bold cyan]Overview[/bold cyan]",
            show_header=True,
            header_style="bold magenta",
            border_style="blue",
            show_lines=True,
        )

        table.add_column("Metric", style="cyan", justify="left")
        table.add_column("Value", style="green", justify="right")

        # Core metrics with color coding
        self._add_table_row(
            table,
            "Current Streak",
            f"{stats.current_streak} days",
            self._get_streak_color(stats.current_streak),
        )
        self._add_table_row(
            table,
            "Longest Streak",
            f"{stats.longest_streak} days",
            "yellow",
        )
        self._add_table_row(
            table,
            "Total Commits",
            str(stats.total_commits),
            "blue",
        )
        self._add_table_row(
            table,
            "Active Days",
            str(stats.active_days),
            "green",
        )
        self._add_table_row(
            table,
            "Contribution Rate",
            f"{stats.contribution_rate:.1%}",
            self._get_rate_color(stats.contribution_rate),
        )
        self._add_table_row(
            table,
            "Avg Commits/Day",
            f"{stats.average_commits_per_day:.2f}",
            "cyan",
        )

        return table

    def _create_date_range_panel(self, stats: StreakStats) -> Panel:
        """
        Create a panel showing date range information.

        Args:
            stats: StreakStats to format.

        Returns:
            Rich Panel with date range.
        """
        from rich.panel import Panel
        from rich.text import Text

        lines = []
        if stats.first_commit_date:
            first = stats.first_commit_date.strftime("%Y-%m-%d")
            lines.append(f"  [cyan]First Commit:[/cyan] {first}")
        if stats.last_commit_date:
            last = stats.last_commit_date.strftime("%Y-%m-%d")
            lines.append(f"  [cyan]Last Commit:[/cyan]  {last}")

        content = Text("\n".join(lines), style="white")
        return Panel(
            content,
            title="[bold cyan]Date Range[/bold cyan]",
            border_style="blue",
            expand=False,
        )

    def _create_weekly_stats_table(self, stats: StreakStats) -> Table:
        """
        Create a table showing weekly activity.

        Args:
            stats: StreakStats to format.

        Returns:
            Rich Table with weekly statistics.
        """
        from rich.table import Table

        table = Table(
            title="[bold cyan]Weekly Activity[/bold cyan]",
            show_header=True,
            header_style="bold magenta",
            border_style="blue",
        )

        table.add_column("Day", style="cyan", justify="left")
        table.add_column("Commits", style="green", justify="right")
        table.add_column("Activity", style="yellow", justify="left")

        weekday_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        max_count = max(stats.weekly_stats.values()) if stats.weekly_stats else 1

        for day in range(7):
            count = stats.weekly_stats.get(day, 0)
            name = weekday_names[day]
            bar = self._create_activity_bar(count, max_count)
            table.add_row(name, str(count), bar)

        return table

    def _create_hourly_stats_table(self, stats: StreakStats) -> Table:
        """
        Create a table showing hourly activity.

        Args:
            stats: StreakStats to format.

        Returns:
            Rich Table with hourly statistics.
        """
        from rich.table import Table

        table = Table(
            title="[bold cyan]Hourly Activity[/bold cyan]",
            show_header=True,
            header_style="bold magenta",
            border_style="blue",
        )

        table.add_column("Hour", style="cyan", justify="left")
        table.add_column("Commits", style="green", justify="right")
        table.add_column("Activity", style="yellow", justify="left")

        # Find peak hour for scaling
        max_count = max(stats.hourly_stats.values()) if stats.hourly_stats else 1

        for hour in range(24):
            count = stats.hourly_stats.get(hour, 0)
            time_str = f"{hour:02d}:00"
            bar = self._create_activity_bar(count, max_count)
            table.add_row(time_str, str(count) if count > 0 else "-", bar)

        return table

    def _create_authors_table(self, stats: StreakStats) -> Table:
        """
        Create a table showing author contributions.

        Args:
            stats: StreakStats to format.

        Returns:
            Rich Table with author statistics.
        """
        from rich.table import Table

        table = Table(
            title=f"[bold cyan]Authors ({stats.total_authors})[/bold cyan]",
            show_header=True,
            header_style="bold magenta",
            border_style="blue",
        )

        table.add_column("Rank", style="cyan", justify="center", width=5)
        table.add_column("Author", style="green", justify="left")
        table.add_column("Commits", style="yellow", justify="right")
        table.add_column("Contribution", style="magenta", justify="left")

        # Sort by commit count
        sorted_authors = sorted(
            stats.author_commits.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        max_count = sorted_authors[0][1] if sorted_authors else 1
        display_limit = 10

        for idx, (author, count) in enumerate(sorted_authors[:display_limit], 1):
            rank = f"#{idx}"
            percentage = (count / stats.total_commits) * 100 if stats.total_commits > 0 else 0
            bar = self._create_percentage_bar(percentage)
            table.add_row(rank, author, str(count), bar)

        if len(sorted_authors) > display_limit:
            remaining = len(sorted_authors) - display_limit
            table.add_row("...", f"... and {remaining} more", "-", "")

        return table

    def _create_contribution_calendar_panel(self, stats: StreakStats) -> Panel:
        """
        Create a panel showing contribution calendar with visual bars.

        Args:
            stats: StreakStats to format.

        Returns:
            Rich Panel with contribution calendar.
        """
        from rich.panel import Panel
        from rich.text import Text

        if not stats.contribution_calendar:
            content = Text("  No contribution data available", style="dim")
            return Panel(
                content,
                title="[bold cyan]Contribution Calendar[/bold cyan]",
                border_style="blue",
            )

        # Sort dates and take last 7 days
        sorted_dates = sorted(stats.contribution_calendar.keys(), reverse=True)[:7]

        lines = []
        max_count = max(stats.contribution_calendar.values()) if stats.contribution_calendar else 1

        for date_key in reversed(sorted_dates):
            count = stats.contribution_calendar.get(date_key, 0)
            bar = self._create_contribution_bar(count, max_count)
            lines.append(f"  [cyan]{date_key}[/cyan]  {bar}  [green]{count}[/green] commits")

        content = Text("\n".join(lines), style="white")
        return Panel(
            content,
            title="[bold cyan]Contribution Calendar (Last 7 Days)[/bold cyan]",
            border_style="blue",
            expand=False,
        )

    def _create_activity_bar(self, count: int, max_count: int) -> str:
        """
        Create a text-based activity bar.

        Args:
            count: Current count value.
            max_count: Maximum count for scaling.

        Returns:
            String representation of activity bar.
        """
        if count == 0:
            return "[dim]░░░░░░░░░░[/dim]"

        bar_length = 10
        filled = int((count / max_count) * bar_length) if max_count > 0 else 0
        filled = min(filled, bar_length)
        empty = bar_length - filled

        return "[green]" + "█" * filled + "[/green][dim]" + "░" * empty + "[/dim]"

    def _create_percentage_bar(self, percentage: float) -> str:
        """
        Create a percentage-based progress bar.

        Args:
            percentage: Percentage value (0-100).

        Returns:
            String representation of progress bar.
        """
        bar_length = 20
        filled = int((percentage / 100) * bar_length)
        filled = min(filled, bar_length)
        empty = bar_length - filled

        return "[green]" + "█" * filled + "[/green][dim]" + "░" * empty + "[/dim]"

    def _create_contribution_bar(self, count: int, max_count: int) -> str:
        """
        Create a contribution visualization bar.

        Args:
            count: Current count value.
            max_count: Maximum count for scaling.

        Returns:
            Rich-formatted string for contribution bar.
        """
        if count == 0:
            return "[dim]░░░░░░░░░░[/dim]"

        bar_length = 10
        filled = int((count / max_count) * bar_length) if max_count > 0 else 0
        filled = min(filled, bar_length)

        # Color based on intensity
        intensity = filled / bar_length if bar_length > 0 else 0
        if intensity > 0.7:
            color = "bright_green"
        elif intensity > 0.4:
            color = "green"
        elif intensity > 0.1:
            color = "yellow"
        else:
            color = "dim"

        empty = bar_length - filled
        return f"[{color}]" + "█" * filled + "[/][dim]" + "░" * empty + "[/]"

    def _get_streak_color(self, streak: int) -> str:
        """
        Get color based on streak length.

        Args:
            streak: Current streak value.

        Returns:
            Color name for Rich.
        """
        if streak >= 30:
            return "bright_green"
        elif streak >= 14:
            return "green"
        elif streak >= 7:
            return "yellow"
        elif streak >= 3:
            return "cyan"
        else:
            return "dim"

    def _get_rate_color(self, rate: float) -> str:
        """
        Get color based on contribution rate.

        Args:
            rate: Contribution rate (0-1).

        Returns:
            Color name for Rich.
        """
        if rate >= 0.8:
            return "bright_green"
        elif rate >= 0.5:
            return "green"
        elif rate >= 0.25:
            return "yellow"
        else:
            return "dim"

    def _add_table_row(
        self,
        table: Table,
        label: str,
        value: str,
        value_color: str | None = None,
    ) -> None:
        """
        Add a row to a table with optional color.

        Args:
            table: Rich Table to add row to.
            label: Row label.
            value: Row value.
            value_color: Optional color for the value.
        """
        if value_color:
            table.add_row(label, f"[{value_color}]{value}[/{value_color}]")
        else:
            table.add_row(label, value)

    def format_header(self, title: str) -> str:
        """
        Format header (returns empty for Rich output).

        Args:
            title: Header title (unused).

        Returns:
            Empty string (Rich handles its own headers).
        """
        return ""

    def format_footer(self) -> str:
        """
        Format footer (returns empty for Rich output).

        Returns:
            Empty string (Rich handles its own formatting).
        """
        return ""

    def _format_as_string(self, stats: StreakStats) -> str:
        """
        Format stats as plain string with Rich markup.

        This method provides a fallback for environments where
        Rich console output cannot be captured properly.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted string with Rich markup.
        """
        from rich.text import Text

        lines = []

        # Title
        title = Text("Git Streak Statistics", style="bold cyan")
        lines.append(str(title))
        lines.append("")

        # Overview as simple text
        lines.append("[bold cyan]Overview[/bold cyan]")
        lines.append(f"  Current Streak: [green]{stats.current_streak} days[/green]")
        lines.append(f"  Longest Streak: [yellow]{stats.longest_streak} days[/yellow]")
        lines.append(f"  Total Commits: [blue]{stats.total_commits}[/blue]")
        lines.append(f"  Active Days: [green]{stats.active_days}[/green]")
        lines.append(f"  Contribution Rate: [cyan]{stats.contribution_rate:.1%}[/cyan]")
        lines.append(f"  Avg Commits/Day: [cyan]{stats.average_commits_per_day:.2f}[/cyan]")

        return "\n".join(lines)
