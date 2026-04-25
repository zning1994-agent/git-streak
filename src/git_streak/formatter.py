"""
Formatter module for git-streak output.

This module provides various formatters to display streak statistics
in different formats (console, JSON, YAML, etc.).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from git_streak.streak import StreakStats


class OutputFormat(Enum):
    """Supported output formats for streak statistics."""

    CONSOLE = "console"
    TEXT = "text"
    JSON = "json"
    YAML = "yaml"
    MARKDOWN = "markdown"
    CSV = "csv"
    RICH = "rich"


class OutputFormat(Enum):
    """Supported output formats for streak statistics."""

    CONSOLE = "console"
    TEXT = "text"
    JSON = "json"
    YAML = "yaml"
    MARKDOWN = "markdown"
    CSV = "csv"
    RICH = "rich"


@dataclass
class FormatterOptions:
    """Options for formatter configuration."""

    show_details: bool = False
    show_authors: bool = False
    show_calendar: bool = False
    show_hourly_stats: bool = False
    show_weekly_stats: bool = False
    compact: bool = False
    indent: int = 2


class BaseFormatter(ABC):
    """
    Abstract base class for output formatters.

    Provides a common interface for formatting StreakStats
    into various output formats.
    """

    def __init__(self, options: FormatterOptions | None = None):
        """
        Initialize the formatter with options.

        Args:
            options: Formatter configuration options.
        """
        self.options = options or FormatterOptions()

    @abstractmethod
    def format(self, stats: StreakStats) -> str:
        """
        Format streak statistics into a string.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted string representation.
        """
        raise NotImplementedError("Subclasses must implement format()")

    @abstractmethod
    def format_header(self, title: str) -> str:
        """
        Format a section header.

        Args:
            title: Header title.

        Returns:
            Formatted header string.
        """
        raise NotImplementedError("Subclasses must implement format_header()")

    @abstractmethod
    def format_footer(self) -> str:
        """
        Format a footer.

        Returns:
            Formatted footer string.
        """
        raise NotImplementedError("Subclasses must implement format_footer()")

    def _format_core_stats(self, stats: StreakStats) -> str:
        """
        Format core streak statistics.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted core statistics.
        """
        lines = []
        lines.append(f"Current Streak: {stats.current_streak} days")
        lines.append(f"Longest Streak: {stats.longest_streak} days")
        lines.append(f"Total Commits: {stats.total_commits}")
        lines.append(f"Active Days: {stats.active_days}")
        lines.append(f"Contribution Rate: {stats.contribution_rate:.1%}")
        return "\n".join(lines)

    def _format_date_range(self, stats: StreakStats) -> str:
        """
        Format date range information.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted date range.
        """
        lines = []
        if stats.first_commit_date:
            lines.append(f"First Commit: {stats.first_commit_date.strftime('%Y-%m-%d')}")
        if stats.last_commit_date:
            lines.append(f"Last Commit: {stats.last_commit_date.strftime('%Y-%m-%d')}")
        return "\n".join(lines)

    def _format_weekly_stats(self, stats: StreakStats) -> str:
        """
        Format weekly statistics.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted weekly statistics.
        """
        if not stats.weekly_stats:
            return ""

        weekday_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        lines = ["Weekly Stats:"]
        for day, count in stats.weekly_stats.items():
            name = weekday_names[day] if day < len(weekday_names) else str(day)
            lines.append(f"  {name}: {count} commits")
        return "\n".join(lines)

    def _format_hourly_stats(self, stats: StreakStats) -> str:
        """
        Format hourly statistics.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted hourly statistics.
        """
        if not stats.hourly_stats:
            return ""

        lines = ["Hourly Stats:"]
        for hour in sorted(stats.hourly_stats.keys()):
            count = stats.hourly_stats[hour]
            if count > 0:
                lines.append(f"  {hour:02d}:00: {count} commits")
        return "\n".join(lines)

    def _format_authors(self, stats: StreakStats) -> str:
        """
        Format author statistics.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted author statistics.
        """
        if not stats.author_commits:
            return ""

        lines = [f"Authors ({stats.total_authors}):"]
        # Sort by commit count descending
        sorted_authors = sorted(
            stats.author_commits.items(),
            key=lambda x: x[1],
            reverse=True,
        )
        for author, count in sorted_authors[:10]:  # Top 10
            lines.append(f"  {author}: {count} commits")
        if len(sorted_authors) > 10:
            lines.append(f"  ... and {len(sorted_authors) - 10} more")
        return "\n".join(lines)

    def _format_contribution_calendar(self, stats: StreakStats) -> str:
        """
        Format contribution calendar.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted contribution calendar.
        """
        if not stats.contribution_calendar:
            return ""

        calendar = stats.contribution_calendar
        lines = ["Contribution Calendar:"]
        # Show last 7 days
        sorted_dates = sorted(calendar.keys(), reverse=True)[:7]
        for date_key in reversed(sorted_dates):
            count = calendar.get(date_key, 0)
            # Simple visualization: ▓ for commits, ░ for no commits
            if count > 0:
                bar = "▓" * min(count, 10)  # Cap at 10 blocks
                lines.append(f"  {date_key}: {count:3d} {bar}")
            else:
                lines.append(f"  {date_key}:   0 ░░░░░░░░░")
        return "\n".join(lines)


class ConsoleFormatter(BaseFormatter):
    """
    Formatter for console output with rich formatting.

    Uses the rich library to create visually appealing
    terminal output with colors and formatting.
    """

    def format(self, stats: StreakStats) -> str:
        """
        Format streak statistics for console output.

        Args:
            stats: StreakStats to format.

        Returns:
            Formatted string for console display.
        """
        lines = []

        # Header
        lines.append(self.format_header("Git Streak Statistics"))
        lines.append("")

        # Core stats
        lines.append(self._format_core_stats(stats))
        lines.append("")

        # Date range
        date_range = self._format_date_range(stats)
        if date_range:
            lines.append(date_range)
            lines.append("")

        # Weekly stats
        if self.options.show_weekly_stats and stats.weekly_stats:
            lines.append(self._format_weekly_stats(stats))
            lines.append("")

        # Hourly stats
        if self.options.show_hourly_stats and stats.hourly_stats:
            lines.append(self._format_hourly_stats(stats))
            lines.append("")

        # Authors
        if self.options.show_authors and stats.author_commits:
            lines.append(self._format_authors(stats))
            lines.append("")

        # Contribution calendar
        if self.options.show_calendar and stats.contribution_calendar:
            lines.append(self._format_contribution_calendar(stats))
            lines.append("")

        # Footer
        lines.append(self.format_footer())

        return "\n".join(lines)

    def format_header(self, title: str) -> str:
        """
        Format a section header with decorative styling.

        Args:
            title: Header title.

        Returns:
            Formatted header.
        """
        width = 50
        border = "=" * width
        padding = (width - len(title) - 2) // 2
        return f"{border}\n{' ' * padding} {title}\n{border}"

    def format_footer(self) -> str:
        """
        Format a footer with decorative styling.

        Returns:
            Formatted footer.
        """
        return "=" * 50


class JsonFormatter(BaseFormatter):
    """
    Formatter for JSON output.

    Outputs streak statistics as formatted JSON
    for machine-readable consumption.
    """

    def format(self, stats: StreakStats) -> str:
        """
        Format streak statistics as JSON.

        Args:
            stats: StreakStats to format.

        Returns:
            JSON-formatted string.
        """
        import json

        data = self._build_output_dict(stats)
        indent = self.options.indent if not self.options.compact else None
        return json.dumps(data, indent=indent, default=str)

    def _build_output_dict(self, stats: StreakStats) -> dict:
        """
        Build output dictionary from stats.

        Args:
            stats: StreakStats to convert.

        Returns:
            Dictionary representation.
        """
        data = {
            "current_streak": stats.current_streak,
            "longest_streak": stats.longest_streak,
            "total_commits": stats.total_commits,
            "active_days": stats.active_days,
            "contribution_rate": round(stats.contribution_rate, 3),
            "average_commits_per_day": round(stats.average_commits_per_day, 2),
        }

        # Add dates if available
        if stats.first_commit_date:
            data["first_commit_date"] = stats.first_commit_date.isoformat()
        if stats.last_commit_date:
            data["last_commit_date"] = stats.last_commit_date.isoformat()

        # Add optional sections based on options
        if self.options.show_details:
            if stats.weekly_stats:
                data["weekly_stats"] = stats.weekly_stats
            if stats.hourly_stats:
                data["hourly_stats"] = stats.hourly_stats

        if self.options.show_authors and stats.author_commits:
            data["authors"] = stats.author_commits
            data["total_authors"] = stats.total_authors

        if self.options.show_calendar and stats.contribution_calendar:
            data["contribution_calendar"] = stats.contribution_calendar

        return data

    def format_header(self, title: str) -> str:
        """
        Format header (not used in JSON, returns empty string).

        Args:
            title: Header title (unused).

        Returns:
            Empty string.
        """
        return ""

    def format_footer(self) -> str:
        """
        Format footer (not used in JSON, returns empty string).

        Returns:
            Empty string.
        """
        return ""


class YAMLFormatter(BaseFormatter):
    """
    Formatter for YAML output.

    Outputs streak statistics as YAML for
    human-readable configuration files.
    """

    def format(self, stats: StreakStats) -> str:
        """
        Format streak statistics as YAML.

        Args:
            stats: StreakStats to format.

        Returns:
            YAML-formatted string.
        """
        try:
            import yaml
        except ImportError:
            # Fallback if PyYAML is not available
            return self._format_yaml_fallback(stats)

        data = self._build_output_dict(stats)
        indent = self.options.indent
        return yaml.dump(data, indent=indent, default_flow_style=False, sort_keys=False)

    def _format_yaml_fallback(self, stats: StreakStats) -> str:
        """
        Fallback YAML formatting without PyYAML.

        Args:
            stats: StreakStats to format.

        Returns:
            Simple YAML-formatted string.
        """
        lines = []
        lines.append(f"current_streak: {stats.current_streak}")
        lines.append(f"longest_streak: {stats.longest_streak}")
        lines.append(f"total_commits: {stats.total_commits}")
        lines.append(f"active_days: {stats.active_days}")
        lines.append(f"contribution_rate: {stats.contribution_rate:.3f}")
        lines.append(f"average_commits_per_day: {stats.average_commits_per_day:.2f}")
        if stats.first_commit_date:
            lines.append(f"first_commit_date: {stats.first_commit_date.isoformat()}")
        if stats.last_commit_date:
            lines.append(f"last_commit_date: {stats.last_commit_date.isoformat()}")
        return "\n".join(lines)

    def _build_output_dict(self, stats: StreakStats) -> dict:
        """
        Build output dictionary from stats.

        Args:
            stats: StreakStats to convert.

        Returns:
            Dictionary representation.
        """
        data = {
            "current_streak": stats.current_streak,
            "longest_streak": stats.longest_streak,
            "total_commits": stats.total_commits,
            "active_days": stats.active_days,
            "contribution_rate": round(stats.contribution_rate, 3),
            "average_commits_per_day": round(stats.average_commits_per_day, 2),
        }

        if stats.first_commit_date:
            data["first_commit_date"] = stats.first_commit_date.isoformat()
        if stats.last_commit_date:
            data["last_commit_date"] = stats.last_commit_date.isoformat()

        if self.options.show_details:
            if stats.weekly_stats:
                data["weekly_stats"] = stats.weekly_stats
            if stats.hourly_stats:
                data["hourly_stats"] = stats.hourly_stats

        if self.options.show_authors and stats.author_commits:
            data["authors"] = stats.author_commits
            data["total_authors"] = stats.total_authors

        if self.options.show_calendar and stats.contribution_calendar:
            data["contribution_calendar"] = stats.contribution_calendar

        return data

    def format_header(self, title: str) -> str:
        """
        Format YAML document start marker.

        Args:
            title: Document title.

        Returns:
            YAML header with comment.
        """
        return f"# {title}\n"

    def format_footer(self) -> str:
        """
        Format footer (not used in YAML, returns empty string).

        Returns:
            Empty string.
        """
        return ""


class MarkdownFormatter(BaseFormatter):
    """
    Formatter for Markdown output.

    Outputs streak statistics as Markdown for
    documentation and GitHub-compatible display.
    """

    def format(self, stats: StreakStats) -> str:
        """
        Format streak statistics as Markdown.

        Args:
            stats: StreakStats to format.

        Returns:
            Markdown-formatted string.
        """
        lines = []

        # Header
        lines.append(self.format_header("Git Streak Statistics"))
        lines.append("")

        # Core stats table
        lines.append("## Overview")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|--------|-------|")
        lines.append(f"| Current Streak | {stats.current_streak} days |")
        lines.append(f"| Longest Streak | {stats.longest_streak} days |")
        lines.append(f"| Total Commits | {stats.total_commits} |")
        lines.append(f"| Active Days | {stats.active_days} |")
        lines.append(f"| Contribution Rate | {stats.contribution_rate:.1%} |")
        lines.append(f"| Avg Commits/Day | {stats.average_commits_per_day:.2f} |")
        lines.append("")

        # Date range
        if stats.first_commit_date or stats.last_commit_date:
            lines.append("## Date Range")
            lines.append("")
            if stats.first_commit_date:
                lines.append(f"- **First Commit:** {stats.first_commit_date.strftime('%Y-%m-%d')}")
            if stats.last_commit_date:
                lines.append(f"- **Last Commit:** {stats.last_commit_date.strftime('%Y-%m-%d')}")
            lines.append("")

        # Weekly stats
        if self.options.show_details and stats.weekly_stats:
            lines.append("## Weekly Activity")
            lines.append("")
            weekday_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            lines.append("| Day | Commits |")
            lines.append("|-----|---------|")
            for day, count in stats.weekly_stats.items():
                name = weekday_names[day] if day < len(weekday_names) else str(day)
                lines.append(f"| {name} | {count} |")
            lines.append("")

        # Authors
        if self.options.show_authors and stats.author_commits:
            lines.append("## Authors")
            lines.append("")
            lines.append(f"**Total Authors:** {stats.total_authors}")
            lines.append("")
            sorted_authors = sorted(
                stats.author_commits.items(),
                key=lambda x: x[1],
                reverse=True,
            )
            lines.append("| Author | Commits |")
            lines.append("|--------|---------|")
            for author, count in sorted_authors[:10]:
                lines.append(f"| {author} | {count} |")
            if len(sorted_authors) > 10:
                lines.append(f"| ... | {len(sorted_authors) - 10} more |")
            lines.append("")

        # Contribution calendar
        if self.options.show_calendar and stats.contribution_calendar:
            lines.append("## Contribution Calendar")
            lines.append("")
            lines.append("| Date | Commits |")
            lines.append("|------|---------|")
            sorted_dates = sorted(stats.contribution_calendar.keys(), reverse=True)[:14]
            for date_key in reversed(sorted_dates):
                count = stats.contribution_calendar.get(date_key, 0)
                lines.append(f"| {date_key} | {count} |")
            lines.append("")

        # Footer
        lines.append(self.format_footer())

        return "\n".join(lines)

    def format_header(self, title: str) -> str:
        """
        Format Markdown heading.

        Args:
            title: Header title.

        Returns:
            Markdown heading.
        """
        return f"# {title}"

    def format_footer(self) -> str:
        """
        Format footer with timestamp.

        Returns:
            Markdown footer.
        """
        from datetime import datetime, timezone

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        return f"\n---\n*Generated by git-streak on {timestamp}*"


class CSVFormatter(BaseFormatter):
    """
    Formatter for CSV output.

    Outputs streak statistics as CSV for
    spreadsheet import and data analysis.
    """

    def format(self, stats: StreakStats) -> str:
        """
        Format streak statistics as CSV.

        Args:
            stats: StreakStats to format.

        Returns:
            CSV-formatted string.
        """
        lines = []

        # Header row
        headers = [
            "metric",
            "value",
        ]
        lines.append(",".join(headers))

        # Core metrics
        core_data = [
            ("current_streak", str(stats.current_streak)),
            ("longest_streak", str(stats.longest_streak)),
            ("total_commits", str(stats.total_commits)),
            ("active_days", str(stats.active_days)),
            ("total_days", str(stats.total_days)),
            ("contribution_rate", f"{stats.contribution_rate:.4f}"),
            ("average_commits_per_day", f"{stats.average_commits_per_day:.2f}"),
            ("total_authors", str(stats.total_authors)),
        ]

        if stats.first_commit_date:
            core_data.append(("first_commit_date", stats.first_commit_date.isoformat()))
        if stats.last_commit_date:
            core_data.append(("last_commit_date", stats.last_commit_date.isoformat()))

        for metric, value in core_data:
            lines.append(f'"{metric}",{value}')

        # Weekly stats
        if self.options.show_details and stats.weekly_stats:
            lines.append("")
            lines.append('"weekly_stats",""')
            weekday_names = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
            for day, count in stats.weekly_stats.items():
                name = weekday_names[day] if day < len(weekday_names) else str(day)
                lines.append(f'"{name}_commits",{count}')

        # Hourly stats
        if self.options.show_details and stats.hourly_stats:
            lines.append("")
            lines.append('"hourly_stats",""')
            for hour in sorted(stats.hourly_stats.keys()):
                count = stats.hourly_stats[hour]
                lines.append(f'"hour_{hour:02d}",{count}')

        # Authors
        if self.options.show_authors and stats.author_commits:
            lines.append("")
            lines.append('"authors",""')
            for author, count in sorted(stats.author_commits.items(), key=lambda x: x[1], reverse=True):
                # Escape quotes in author names
                author_escaped = author.replace('"', '""')
                lines.append(f'"{author_escaped}",{count}')

        return "\n".join(lines)

    def format_header(self, title: str) -> str:
        """
        Format CSV header (returns empty for CSV format).

        Args:
            title: Header title (unused).

        Returns:
            Empty string.
        """
        return ""

    def format_footer(self) -> str:
        """
        Format CSV footer (returns empty for CSV format).

        Returns:
            Empty string.
        """
        return ""


class TextFormatter(BaseFormatter):
    """
    Formatter for plain text output.

    Produces clean, readable text output without any special
    formatting characters or Unicode symbols. Suitable for
    simple text files or output where rich formatting is not available.
    """

    def format(self, stats: StreakStats) -> str:
        """
        Format streak statistics as plain text.

        Args:
            stats: StreakStats to format.

        Returns:
            Plain text formatted string.
        """
        lines = []

        # Title
        lines.append(self.format_header("Git Streak Statistics"))
        lines.append("")

        # Core stats section
        lines.append("Summary:")
        lines.append(f"  Current Streak:   {stats.current_streak} days")
        lines.append(f"  Longest Streak:   {stats.longest_streak} days")
        lines.append(f"  Total Commits:    {stats.total_commits}")
        lines.append(f"  Active Days:      {stats.active_days}")
        lines.append(f"  Total Days:       {stats.total_days}")
        lines.append(f"  Contribution Rate: {stats.contribution_rate:.1%}")
        lines.append(f"  Avg Commits/Day:  {stats.average_commits_per_day:.2f}")
        lines.append("")

        # Date range
        date_info = self._format_date_range_plain(stats)
        if date_info:
            lines.append("Date Range:")
            for line in date_info:
                lines.append(f"  {line}")
            lines.append("")

        # Weekly stats
        if self.options.show_weekly_stats and stats.weekly_stats:
            weekly = self._format_weekly_stats_plain(stats)
            lines.append("Weekly Activity:")
            for line in weekly:
                lines.append(f"  {line}")
            lines.append("")

        # Hourly stats
        if self.options.show_hourly_stats and stats.hourly_stats:
            hourly = self._format_hourly_stats_plain(stats)
            lines.append("Hourly Activity:")
            for line in hourly:
                lines.append(f"  {line}")
            lines.append("")

        # Authors
        if self.options.show_authors and stats.author_commits:
            authors = self._format_authors_plain(stats)
            lines.append("Authors:")
            for line in authors:
                lines.append(f"  {line}")
            lines.append("")

        # Contribution calendar
        if self.options.show_calendar and stats.contribution_calendar:
            calendar = self._format_contribution_calendar_plain(stats)
            lines.append("Contribution Calendar (Last 7 Days):")
            for line in calendar:
                lines.append(f"  {line}")
            lines.append("")

        lines.append(self.format_footer())

        return "\n".join(lines)

    def format_header(self, title: str) -> str:
        """
        Format a simple text header.

        Args:
            title: Header title.

        Returns:
            Simple header with dashes.
        """
        return title

    def format_footer(self) -> str:
        """
        Format a simple text footer.

        Returns:
            Simple footer with dashes.
        """
        return "-" * 40

    def _format_date_range_plain(self, stats: StreakStats) -> list[str]:
        """
        Format date range as plain text list.

        Args:
            stats: StreakStats to format.

        Returns:
            List of formatted date range lines.
        """
        lines = []
        if stats.first_commit_date:
            lines.append(f"First Commit: {stats.first_commit_date.strftime('%Y-%m-%d')}")
        if stats.last_commit_date:
            lines.append(f"Last Commit:  {stats.last_commit_date.strftime('%Y-%m-%d')}")
        return lines

    def _format_weekly_stats_plain(self, stats: StreakStats) -> list[str]:
        """
        Format weekly stats as plain text list.

        Args:
            stats: StreakStats to format.

        Returns:
            List of formatted weekly stat lines.
        """
        if not stats.weekly_stats:
            return []

        weekday_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        lines = []
        for day in range(7):
            count = stats.weekly_stats.get(day, 0)
            name = weekday_names[day]
            lines.append(f"{name:>9}: {count} commits")
        return lines

    def _format_hourly_stats_plain(self, stats: StreakStats) -> list[str]:
        """
        Format hourly stats as plain text list.

        Args:
            stats: StreakStats to format.

        Returns:
            List of formatted hourly stat lines.
        """
        if not stats.hourly_stats:
            return []

        lines = []
        for hour in range(24):
            count = stats.hourly_stats.get(hour, 0)
            if count > 0:
                lines.append(f"{hour:02d}:00 - {hour:02d}:59: {count} commits")
        return lines

    def _format_authors_plain(self, stats: StreakStats) -> list[str]:
        """
        Format author stats as plain text list.

        Args:
            stats: StreakStats to format.

        Returns:
            List of formatted author lines.
        """
        if not stats.author_commits:
            return []

        lines = [f"Total Authors: {stats.total_authors}"]
        sorted_authors = sorted(
            stats.author_commits.items(),
            key=lambda x: x[1],
            reverse=True,
        )
        for author, count in sorted_authors[:10]:
            lines.append(f"{author}: {count} commits")
        if len(sorted_authors) > 10:
            lines.append(f"... and {len(sorted_authors) - 10} more")
        return lines

    def _format_contribution_calendar_plain(self, stats: StreakStats) -> list[str]:
        """
        Format contribution calendar as plain text list.

        Args:
            stats: StreakStats to format.

        Returns:
            List of formatted calendar lines.
        """
        if not stats.contribution_calendar:
            return []

        calendar = stats.contribution_calendar
        lines = []
        sorted_dates = sorted(calendar.keys(), reverse=True)[:7]
        for date_key in reversed(sorted_dates):
            count = calendar.get(date_key, 0)
            lines.append(f"{date_key}: {count} commits")
        return lines


def get_formatter(
    format_type: OutputFormat,
    options: FormatterOptions | None = None,
) -> BaseFormatter:
    """
    Get a formatter instance for the specified output format.

    Args:
        format_type: The output format type.
        options: Formatter configuration options.

    Returns:
        BaseFormatter instance for the specified format.

    Raises:
        ValueError: If the format type is not supported.
    """
    formatters = {
        OutputFormat.CONSOLE: ConsoleFormatter,
        OutputFormat.TEXT: TextFormatter,
        OutputFormat.JSON: JsonFormatter,
        OutputFormat.YAML: YAMLFormatter,
        OutputFormat.MARKDOWN: MarkdownFormatter,
        OutputFormat.CSV: CSVFormatter,
        OutputFormat.RICH: RichFormatter,
    }

    formatter_class = formatters.get(format_type)
    if formatter_class is None:
        raise ValueError(f"Unsupported output format: {format_type}")

    return formatter_class(options)


# Import RichFormatter lazily to avoid import errors if Rich is not installed
try:
    from git_streak.formatters.rich_formatter import RichFormatter
except ImportError:
    # Fallback: RichFormatter will be None, but Rich is a required dependency
    # so this should not happen in normal usage
    RichFormatter = None  # type: ignore[assignment, misc]


def format_aggregated_stats(
    aggregated: "AggregatedStats",
    format_type: OutputFormat,
    options: FormatterOptions | None = None,
) -> str:
    """
    Format aggregated statistics into a string.

    Args:
        aggregated: AggregatedStats to format.
        format_type: Output format type.
        options: Formatter options.

    Returns:
        Formatted string representation.
    """
    options = options or FormatterOptions()

    if format_type == OutputFormat.JSON:
        return _format_aggregated_json(aggregated)
    elif format_type == OutputFormat.YAML:
        return _format_aggregated_yaml(aggregated)
    elif format_type == OutputFormat.CSV:
        return _format_aggregated_csv(aggregated)
    elif format_type == OutputFormat.MARKDOWN:
        return _format_aggregated_markdown(aggregated)
    elif format_type == OutputFormat.RICH:
        return _format_aggregated_rich(aggregated, options)
    elif format_type == OutputFormat.TEXT:
        return _format_aggregated_text(aggregated)
    else:
        # Console format
        return _format_aggregated_console(aggregated)


def _format_aggregated_json(aggregated: "AggregatedStats") -> str:
    """Format aggregated stats as JSON."""
    import json

    data = aggregated.to_dict()
    data["repository_stats"] = [
        {
            "name": r.name,
            "path": str(r.path),
            "has_stats": r.has_stats,
            "error": r.error,
            "stats": r.stats.to_dict() if r.stats else None,
        }
        for r in aggregated.repository_stats
    ]
    data["unique_authors"] = list(aggregated.unique_authors)
    return json.dumps(data, indent=2, default=str)


def _format_aggregated_yaml(aggregated: "AggregatedStats") -> str:
    """Format aggregated stats as YAML."""
    try:
        import yaml
    except ImportError:
        return _format_aggregated_yaml_fallback(aggregated)

    data = aggregated.to_dict()
    data["repository_stats"] = [
        {
            "name": r.name,
            "path": str(r.path),
            "total_commits": r.stats.total_commits if r.stats else 0,
            "current_streak": r.stats.current_streak if r.stats else 0,
            "longest_streak": r.stats.longest_streak if r.stats else 0,
        }
        for r in aggregated.repository_stats
    ]
    data["unique_authors"] = list(aggregated.unique_authors)
    return yaml.dump(data, default_flow_style=False, sort_keys=False)


def _format_aggregated_yaml_fallback(aggregated: "AggregatedStats") -> str:
    """Fallback YAML formatting without PyYAML."""
    lines = []
    lines.append(f"total_repositories: {aggregated.total_repositories}")
    lines.append(f"repositories_analyzed: {aggregated.repositories_analyzed}")
    lines.append(f"total_commits: {aggregated.total_commits}")
    lines.append(f"total_authors: {aggregated.total_authors}")
    lines.append(f"max_current_streak: {aggregated.max_current_streak}")
    lines.append(f"max_longest_streak: {aggregated.max_longest_streak}")
    return "\n".join(lines)


def _format_aggregated_csv(aggregated: "AggregatedStats") -> str:
    """Format aggregated stats as CSV."""
    lines = []
    lines.append("metric,value")

    data = aggregated.to_dict()
    for key, value in data.items():
        if key not in ("repository_stats", "unique_authors", "calculated_at"):
            lines.append(f'"{key}",{value}')

    lines.append("")
    lines.append("repository,commits,current_streak,longest_streak")
    for r in aggregated.repository_stats:
        commits = r.stats.total_commits if r.stats else 0
        current = r.stats.current_streak if r.stats else 0
        longest = r.stats.longest_streak if r.stats else 0
        lines.append(f'"{r.name}",{commits},{current},{longest}')

    return "\n".join(lines)


def _format_aggregated_markdown(aggregated: "AggregatedStats") -> str:
    """Format aggregated stats as Markdown."""
    lines = []

    lines.append("# Multi-Repository Git Streak Report")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|--------|-------|")
    lines.append(f"| Total Repositories | {aggregated.total_repositories} |")
    lines.append(f"| Repositories Analyzed | {aggregated.repositories_analyzed} |")
    lines.append(f"| Total Commits | {aggregated.total_commits} |")
    lines.append(f"| Unique Authors | {aggregated.total_authors} |")
    lines.append(f"| Max Current Streak | {aggregated.max_current_streak} days |")
    lines.append(f"| Max Longest Streak | {aggregated.max_longest_streak} days |")
    lines.append(f"| Best Streak Repo | {aggregated.max_longest_streak_repo} |")
    lines.append("")

    lines.append("## Repositories")
    lines.append("")
    lines.append("| Repository | Commits | Current Streak | Longest Streak |")
    lines.append("|------------|---------|----------------|----------------|")

    for r in aggregated.get_top_repositories(limit=20, sort_by="commits"):
        commits = r.stats.total_commits if r.stats else 0
        current = r.stats.current_streak if r.stats else 0
        longest = r.stats.longest_streak if r.stats else 0
        lines.append(f"| {r.name} | {commits} | {current} | {longest} |")

    lines.append("")
    lines.append(f"*Report generated at {aggregated.calculated_at.strftime('%Y-%m-%d %H:%M:%S UTC') if aggregated.calculated_at else 'N/A'}*")

    return "\n".join(lines)


def _format_aggregated_text(aggregated: "AggregatedStats") -> str:
    """Format aggregated stats as plain text."""
    lines = []

    lines.append("Multi-Repository Git Streak Report")
    lines.append("=" * 50)
    lines.append("")
    lines.append("Summary:")
    lines.append(f"  Total Repositories: {aggregated.total_repositories}")
    lines.append(f"  Repositories Analyzed: {aggregated.repositories_analyzed}")
    lines.append(f"  Total Commits: {aggregated.total_commits}")
    lines.append(f"  Unique Authors: {aggregated.total_authors}")
    lines.append(f"  Max Current Streak: {aggregated.max_current_streak} days")
    lines.append(f"  Max Longest Streak: {aggregated.max_longest_streak} days ({aggregated.max_longest_streak_repo})")
    lines.append("")

    lines.append("Top Repositories:")
    for idx, r in enumerate(aggregated.get_top_repositories(limit=10, sort_by="commits"), 1):
        commits = r.stats.total_commits if r.stats else 0
        current = r.stats.current_streak if r.stats else 0
        longest = r.stats.longest_streak if r.stats else 0
        lines.append(f"  {idx}. {r.name}: {commits} commits (streak: {current}/{longest})")

    return "\n".join(lines)


def _format_aggregated_console(aggregated: "AggregatedStats") -> str:
    """Format aggregated stats for console output."""
    return _format_aggregated_text(aggregated)


def _format_aggregated_rich(
    aggregated: "AggregatedStats",
    options: FormatterOptions,
) -> str:
    """Format aggregated stats using Rich."""
    from io import StringIO
    from rich.console import Console
    from rich.table import Table

    output = StringIO()
    console = Console(file=output, force_terminal=True)

    # Title
    console.print("[bold cyan]Multi-Repository Git Streak Report[/bold cyan]")
    console.print()

    # Summary Table
    summary_table = Table(
        title="[bold cyan]Summary[/bold cyan]",
        show_header=False,
        border_style="blue",
    )
    summary_table.add_column("Metric", style="cyan")
    summary_table.add_column("Value", style="green")

    summary_table.add_row("Total Repositories", str(aggregated.total_repositories))
    summary_table.add_row("Repositories Analyzed", str(aggregated.repositories_analyzed))
    summary_table.add_row("Total Commits", str(aggregated.total_commits))
    summary_table.add_row("Unique Authors", str(aggregated.total_authors))
    summary_table.add_row("Max Current Streak", f"{aggregated.max_current_streak} days")
    summary_table.add_row("Max Longest Streak", f"{aggregated.max_longest_streak} days")
    summary_table.add_row("Best Streak Repo", aggregated.max_longest_streak_repo or "N/A")

    console.print(summary_table)
    console.print()

    # Repositories Table
    if aggregated.repository_stats:
        repos_table = Table(
            title="[bold cyan]Repositories[/bold cyan]",
            show_header=True,
            header_style="bold magenta",
            border_style="blue",
        )
        repos_table.add_column("#", justify="center", style="cyan", width=4)
        repos_table.add_column("Repository", style="green")
        repos_table.add_column("Commits", justify="right", style="yellow")
        repos_table.add_column("Current", justify="right", style="cyan")
        repos_table.add_column("Longest", justify="right", style="magenta")

        for idx, r in enumerate(aggregated.get_top_repositories(limit=15, sort_by="commits"), 1):
            commits = r.stats.total_commits if r.stats else 0
            current = r.stats.current_streak if r.stats else 0
            longest = r.stats.longest_streak if r.stats else 0
            repos_table.add_row(str(idx), r.name, str(commits), str(current), str(longest))

        console.print(repos_table)

    result = output.getvalue()
    output.close()
    return result
