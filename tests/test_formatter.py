"""
Tests for formatter module.

Tests the BaseFormatter abstract class and all concrete
formatter implementations (Console, JSON, YAML, Markdown, CSV).
"""

from datetime import datetime, timezone

import pytest

from git_streak.formatter import (
    BaseFormatter,
    ConsoleFormatter,
    CSVFormatter,
    FormatterOptions,
    JSONFormatter,
    MarkdownFormatter,
    OutputFormat,
    TextFormatter,
    YAMLFormatter,
    get_formatter,
)
from git_streak.streak import DailyCommit, StreakStats


def create_stats(
    current_streak: int = 5,
    longest_streak: int = 10,
    total_commits: int = 50,
    active_days: int = 25,
    total_days: int = 30,
) -> StreakStats:
    """Create a test StreakStats instance."""
    now = datetime.now(timezone.utc)
    return StreakStats(
        current_streak=current_streak,
        longest_streak=longest_streak,
        total_commits=total_commits,
        active_days=active_days,
        total_days=total_days,
        average_commits_per_day=total_commits / active_days if active_days > 0 else 0,
        first_commit_date=now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        last_commit_date=now,
        calculated_at=now,
        daily_commits={
            "2024-01-15": DailyCommit(
                date=datetime(2024, 1, 15, tzinfo=timezone.utc),
                count=3,
                authors={"Test User"},
            )
        },
        weekly_stats={0: 5, 1: 8, 2: 7, 3: 10, 4: 12, 5: 4, 6: 4},
        hourly_stats={9: 15, 10: 12, 14: 10, 15: 8, 18: 5},
        total_authors=2,
        author_commits={"Test User": 45, "Another User": 5},
        contribution_calendar={
            "2024-01-15": 3,
            "2024-01-14": 2,
            "2024-01-13": 0,
            "2024-01-12": 5,
            "2024-01-11": 1,
            "2024-01-10": 0,
            "2024-01-09": 4,
        },
    )


class TestFormatterOptions:
    """Tests for FormatterOptions dataclass."""

    def test_default_values(self):
        """Test default option values."""
        options = FormatterOptions()

        assert options.show_details is False
        assert options.show_authors is False
        assert options.show_calendar is False
        assert options.show_hourly_stats is False
        assert options.show_weekly_stats is False
        assert options.compact is False
        assert options.indent == 2

    def test_custom_values(self):
        """Test custom option values."""
        options = FormatterOptions(
            show_details=True,
            show_authors=True,
            show_calendar=True,
            compact=True,
            indent=4,
        )

        assert options.show_details is True
        assert options.show_authors is True
        assert options.show_calendar is True
        assert options.compact is True
        assert options.indent == 4


class TestOutputFormat:
    """Tests for OutputFormat enum."""

    def test_format_values(self):
        """Test OutputFormat enum values."""
        assert OutputFormat.CONSOLE.value == "console"
        assert OutputFormat.TEXT.value == "text"
        assert OutputFormat.JSON.value == "json"
        assert OutputFormat.YAML.value == "yaml"
        assert OutputFormat.MARKDOWN.value == "markdown"
        assert OutputFormat.CSV.value == "csv"

    def test_format_count(self):
        """Test number of formats."""
        assert len(OutputFormat) == 6


class TestConsoleFormatter:
    """Tests for ConsoleFormatter class."""

    def test_format_basic(self):
        """Test basic console formatting."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "Current Streak: 5 days" in output
        assert "Longest Streak: 10 days" in output
        assert "Total Commits: 50" in output
        assert "Active Days: 25" in output

    def test_format_header(self):
        """Test header formatting."""
        formatter = ConsoleFormatter()
        header = formatter.format_header("Test Title")

        assert "=" in header
        assert "Test Title" in header

    def test_format_footer(self):
        """Test footer formatting."""
        formatter = ConsoleFormatter()
        footer = formatter.format_footer()

        assert "=" in footer

    def test_format_with_options(self):
        """Test formatting with different options."""
        options = FormatterOptions(show_authors=True, show_calendar=True)
        formatter = ConsoleFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Test User: 45 commits" in output
        assert "Contribution Calendar:" in output

    def test_format_compact(self):
        """Test compact formatting option."""
        options = FormatterOptions(compact=True)
        formatter = ConsoleFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Current Streak: 5 days" in output


class TestJSONFormatter:
    """Tests for JSONFormatter class."""

    def test_format_basic(self):
        """Test basic JSON formatting."""
        formatter = JSONFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        # Should be valid JSON
        import json

        data = json.loads(output)
        assert data["current_streak"] == 5
        assert data["longest_streak"] == 10
        assert data["total_commits"] == 50
        assert data["active_days"] == 25

    def test_format_compact(self):
        """Test compact JSON formatting."""
        options = FormatterOptions(compact=True)
        formatter = JSONFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        # Should be valid JSON
        import json

        data = json.loads(output)
        assert data["current_streak"] == 5

    def test_format_indent(self):
        """Test custom indent level."""
        options = FormatterOptions(indent=4)
        formatter = JSONFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "    " in output  # 4 spaces

    def test_format_with_show_details(self):
        """Test formatting with show_details option."""
        options = FormatterOptions(show_details=True)
        formatter = JSONFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "weekly_stats" in data
        assert "hourly_stats" in data

    def test_format_with_show_authors(self):
        """Test formatting with show_authors option."""
        options = FormatterOptions(show_authors=True)
        formatter = JSONFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "authors" in data
        assert data["total_authors"] == 2

    def test_format_with_show_calendar(self):
        """Test formatting with show_calendar option."""
        options = FormatterOptions(show_calendar=True)
        formatter = JSONFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "contribution_calendar" in data

    def test_format_header_footer_empty(self):
        """Test that header and footer return empty strings."""
        formatter = JSONFormatter()

        assert formatter.format_header("Title") == ""
        assert formatter.format_footer() == ""

    def test_format_minimal_stats(self):
        """Test formatting with minimal stats."""
        formatter = JSONFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert data["current_streak"] == 0
        assert data["longest_streak"] == 0


class TestYAMLFormatter:
    """Tests for YAMLFormatter class."""

    def test_format_basic(self):
        """Test basic YAML formatting."""
        formatter = YAMLFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "current_streak: 5" in output
        assert "longest_streak: 10" in output
        assert "total_commits: 50" in output

    def test_format_header(self):
        """Test YAML header formatting."""
        formatter = YAMLFormatter()
        header = formatter.format_header("Git Stats")

        assert "# Git Stats" in header

    def test_format_footer_empty(self):
        """Test that footer returns empty string."""
        formatter = YAMLFormatter()
        assert formatter.format_footer() == ""

    def test_format_with_show_details(self):
        """Test formatting with show_details option."""
        options = FormatterOptions(show_details=True)
        formatter = YAMLFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "weekly_stats:" in output
        assert "hourly_stats:" in output

    def test_format_with_show_authors(self):
        """Test formatting with show_authors option."""
        options = FormatterOptions(show_authors=True)
        formatter = YAMLFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "authors:" in output
        assert "total_authors: 2" in output


class TestMarkdownFormatter:
    """Tests for MarkdownFormatter class."""

    def test_format_basic(self):
        """Test basic Markdown formatting."""
        formatter = MarkdownFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "# Git Streak Statistics" in output
        assert "| Current Streak | 5 days |" in output
        assert "| Longest Streak | 10 days |" in output

    def test_format_header(self):
        """Test Markdown header formatting."""
        formatter = MarkdownFormatter()

        header = formatter.format_header("My Stats")

        assert header == "# My Stats"

    def test_format_footer_has_timestamp(self):
        """Test footer includes timestamp."""
        formatter = MarkdownFormatter()
        footer = formatter.format_footer()

        assert "git-streak" in footer
        assert "UTC" in footer

    def test_format_with_show_details(self):
        """Test formatting with show_details option."""
        options = FormatterOptions(show_details=True)
        formatter = MarkdownFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "## Weekly Activity" in output
        assert "| Monday |" in output

    def test_format_with_show_authors(self):
        """Test formatting with show_authors option."""
        options = FormatterOptions(show_authors=True)
        formatter = MarkdownFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "## Authors" in output
        assert "Total Authors: 2" in output

    def test_format_date_range(self):
        """Test date range in output."""
        formatter = MarkdownFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "## Date Range" in output
        assert "First Commit:" in output
        assert "Last Commit:" in output

    def test_format_contribution_calendar(self):
        """Test contribution calendar formatting."""
        options = FormatterOptions(show_calendar=True)
        formatter = MarkdownFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "## Contribution Calendar" in output
        assert "| Date | Commits |" in output


class TestCSVFormatter:
    """Tests for CSVFormatter class."""

    def test_format_basic(self):
        """Test basic CSV formatting."""
        formatter = CSVFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        lines = output.split("\n")
        assert '"metric",value' in lines[0]
        assert '"current_streak",5' in output
        assert '"longest_streak",10' in output

    def test_format_header_footer_empty(self):
        """Test that header and footer return empty strings."""
        formatter = CSVFormatter()

        assert formatter.format_header("Title") == ""
        assert formatter.format_footer() == ""

    def test_format_with_show_details(self):
        """Test formatting with show_details option."""
        options = FormatterOptions(show_details=True)
        formatter = CSVFormatter(options)
        stats = create_stats()

        output = formatter.format(output)

        assert '"weekly_stats",""' in output
        assert '"monday",' in output

    def test_format_with_show_authors(self):
        """Test formatting with show_authors option."""
        options = FormatterOptions(show_authors=True)
        formatter = CSVFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert '"authors",""' in output
        assert '"Test User",45' in output

    def test_format_escapes_quotes(self):
        """Test that CSV formatter escapes quotes in author names."""
        formatter = CSVFormatter()
        stats = create_stats()
        stats.author_commits = {'User "Quote" Name': 10}

        output = formatter.format(
            stats,
        )

        # Quotes should be escaped as ""
        assert '"User ""Quote"" Name",10' in output


class TestTextFormatter:
    """Tests for TextFormatter class."""

    def test_format_basic(self):
        """Test basic text formatting."""
        formatter = TextFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "Git Streak Statistics" in output
        assert "Summary:" in output
        assert "Current Streak:" in output
        assert "Longest Streak:" in output
        assert "Total Commits:" in output
        assert "5 days" in output
        assert "10 days" in output

    def test_format_header(self):
        """Test simple header formatting."""
        formatter = TextFormatter()
        header = formatter.format_header("Test Title")

        assert header == "Test Title"

    def test_format_footer(self):
        """Test footer formatting."""
        formatter = TextFormatter()
        footer = formatter.format_footer()

        assert "-" in footer
        assert len(footer) == 40

    def test_format_no_unicode(self):
        """Test that output contains no Unicode special characters."""
        formatter = TextFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        # Should not contain Unicode block characters
        assert "▓" not in output
        assert "░" not in output
        assert "=" not in output or output.count("=") == 40  # Only in footer

    def test_format_with_weekly_stats(self):
        """Test formatting with weekly stats option."""
        options = FormatterOptions(show_weekly_stats=True)
        formatter = TextFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Weekly Activity:" in output
        assert "Monday" in output
        assert "Tuesday" in output
        assert "commits" in output

    def test_format_with_hourly_stats(self):
        """Test formatting with hourly stats option."""
        options = FormatterOptions(show_hourly_stats=True)
        formatter = TextFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Hourly Activity:" in output
        assert "09:00" in output
        assert "commits" in output

    def test_format_with_authors(self):
        """Test formatting with authors option."""
        options = FormatterOptions(show_authors=True)
        formatter = TextFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Authors:" in output
        assert "Total Authors:" in output
        assert "Test User:" in output

    def test_format_with_calendar(self):
        """Test formatting with calendar option."""
        options = FormatterOptions(show_calendar=True)
        formatter = TextFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Contribution Calendar" in output
        assert "2024-01-15:" in output

    def test_format_date_range(self):
        """Test date range formatting."""
        formatter = TextFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "Date Range:" in output
        assert "First Commit:" in output
        assert "Last Commit:" in output

    def test_format_empty_stats(self):
        """Test formatting with empty stats."""
        formatter = TextFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        assert "Git Streak Statistics" in output
        assert "0 days" in output
        assert "0" in output

    def test_format_date_range_plain(self):
        """Test _format_date_range_plain helper."""
        formatter = TextFormatter()
        stats = create_stats()

        result = formatter._format_date_range_plain(stats)

        assert len(result) == 2
        assert "First Commit:" in result[0]
        assert "Last Commit:" in result[1]

    def test_format_weekly_stats_plain(self):
        """Test _format_weekly_stats_plain helper."""
        formatter = TextFormatter()
        stats = create_stats()

        result = formatter._format_weekly_stats_plain(stats)

        assert len(result) == 7
        assert "Monday" in result[0]
        assert "Sunday" in result[6]

    def test_format_hourly_stats_plain(self):
        """Test _format_hourly_stats_plain helper."""
        formatter = TextFormatter()
        stats = create_stats()

        result = formatter._format_hourly_stats_plain(stats)

        assert len(result) == 5  # Only hours with commits
        assert "09:00" in result[0]

    def test_format_authors_plain(self):
        """Test _format_authors_plain helper."""
        formatter = TextFormatter()
        stats = create_stats()

        result = formatter._format_authors_plain(stats)

        assert "Total Authors: 2" in result[0]
        assert "Test User:" in result[1]

    def test_format_contribution_calendar_plain(self):
        """Test _format_contribution_calendar_plain helper."""
        formatter = TextFormatter()
        stats = create_stats()

        result = formatter._format_contribution_calendar_plain(stats)

        assert len(result) == 7
        assert "2024-01-09:" in result[0]

    def test_format_aligned_columns(self):
        """Test that output has proper alignment."""
        formatter = TextFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        lines = output.split("\n")
        summary_idx = lines.index("Summary:")
        current_streak_idx = summary_idx + 1

        # Check alignment
        assert "Current Streak:" in lines[current_streak_idx]
        assert "   5" in lines[current_streak_idx]  # Numbers aligned


class TestGetFormatter:
    """Tests for get_formatter factory function."""

    def test_get_console_formatter(self):
        """Test getting console formatter."""
        formatter = get_formatter(OutputFormat.CONSOLE)

        assert isinstance(formatter, ConsoleFormatter)

    def test_get_text_formatter(self):
        """Test getting text formatter."""
        formatter = get_formatter(OutputFormat.TEXT)

        assert isinstance(formatter, TextFormatter)

    def test_get_json_formatter(self):
        """Test getting JSON formatter."""
        formatter = get_formatter(OutputFormat.JSON)

        assert isinstance(formatter, JSONFormatter)

    def test_get_yaml_formatter(self):
        """Test getting YAML formatter."""
        formatter = get_formatter(OutputFormat.YAML)

        assert isinstance(formatter, YAMLFormatter)

    def test_get_markdown_formatter(self):
        """Test getting Markdown formatter."""
        formatter = get_formatter(OutputFormat.MARKDOWN)

        assert isinstance(formatter, MarkdownFormatter)

    def test_get_csv_formatter(self):
        """Test getting CSV formatter."""
        formatter = get_formatter(OutputFormat.CSV)

        assert isinstance(formatter, CSVFormatter)

    def test_get_formatter_with_options(self):
        """Test getting formatter with options."""
        options = FormatterOptions(show_details=True)
        formatter = get_formatter(OutputFormat.JSON, options)

        assert isinstance(formatter, JSONFormatter)
        assert formatter.options.show_details is True

    def test_get_formatter_invalid_type(self):
        """Test getting formatter with invalid type raises ValueError."""
        from enum import Enum

        class InvalidFormat(Enum):
            INVALID = "invalid"

        with pytest.raises(ValueError, match="Unsupported output format"):
            get_formatter(InvalidFormat.INVALID)  # type: ignore


class TestBaseFormatterHelpers:
    """Tests for BaseFormatter helper methods."""

    def test_format_core_stats(self):
        """Test _format_core_stats helper."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter._format_core_stats(stats)

        assert "Current Streak: 5 days" in output
        assert "Longest Streak: 10 days" in output
        assert "Total Commits: 50" in output
        assert "Active Days: 25" in output
        assert "Contribution Rate: 50.0%" in output

    def test_format_date_range(self):
        """Test _format_date_range helper."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter._format_date_range(stats)

        assert "First Commit:" in output
        assert "Last Commit:" in output

    def test_format_date_range_no_dates(self):
        """Test _format_date_range with no dates."""
        formatter = ConsoleFormatter()
        stats = StreakStats()

        output = formatter._format_date_range(stats)

        assert output == ""

    def test_format_weekly_stats(self):
        """Test _format_weekly_stats helper."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter._format_weekly_stats(stats)

        assert "Weekly Stats:" in output
        assert "Mon:" in output
        assert "Tue:" in output

    def test_format_weekly_stats_empty(self):
        """Test _format_weekly_stats with no data."""
        formatter = ConsoleFormatter()
        stats = StreakStats()

        output = formatter._format_weekly_stats(stats)

        assert output == ""

    def test_format_hourly_stats(self):
        """Test _format_hourly_stats helper."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter._format_hourly_stats(stats)

        assert "Hourly Stats:" in output
        assert "09:00:" in output
        assert "10:00:" in output

    def test_format_hourly_stats_empty(self):
        """Test _format_hourly_stats with no data."""
        formatter = ConsoleFormatter()
        stats = StreakStats()

        output = formatter._format_hourly_stats(stats)

        assert output == ""

    def test_format_authors(self):
        """Test _format_authors helper."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter._format_authors(stats)

        assert "Authors (2):" in output
        assert "Test User: 45 commits" in output

    def test_format_authors_empty(self):
        """Test _format_authors with no data."""
        formatter = ConsoleFormatter()
        stats = StreakStats()

        output = formatter._format_authors(stats)

        assert output == ""

    def test_format_authors_top_10(self):
        """Test _format_authors limits to top 10."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        # Add more authors
        for i in range(15):
            stats.author_commits[f"User {i}"] = i
        stats.total_authors = 17

        output = formatter._format_authors(stats)

        # Should show top 10 plus "... and X more"
        assert "... and 7 more" in output

    def test_format_contribution_calendar(self):
        """Test _format_contribution_calendar helper."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter._format_contribution_calendar(stats)

        assert "Contribution Calendar:" in output
        assert "2024-01-15:" in output

    def test_format_contribution_calendar_empty(self):
        """Test _format_contribution_calendar with no data."""
        formatter = ConsoleFormatter()
        stats = StreakStats()

        output = formatter._format_contribution_calendar(stats)

        assert output == ""

    def test_format_contribution_calendar_visualization(self):
        """Test contribution calendar shows ▓ for commits."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter._format_contribution_calendar(stats)

        # Should contain block characters
        assert "▓" in output or "░" in output


class TestFormatterIntegration:
    """Integration tests for formatters with various stats configurations."""

    def test_all_formats_handle_empty_stats(self):
        """Test all formatters handle empty StreakStats."""
        stats = StreakStats()

        for format_type in OutputFormat:
            formatter = get_formatter(format_type)
            output = formatter.format(stats)

            assert output is not None
            assert isinstance(output, str)

    def test_all_formats_handle_large_stats(self):
        """Test all formatters handle large StreakStats."""
        stats = StreakStats(
            current_streak=100,
            longest_streak=365,
            total_commits=10000,
            active_days=500,
            total_days=1000,
            average_commits_per_day=20.0,
            weekly_stats={i: 100 for i in range(7)},
            hourly_stats={i: 50 for i in range(24)},
            total_authors=50,
            author_commits={f"User {i}": 200 for i in range(50)},
            contribution_calendar={f"2024-{i//30+1:02d}-{i%30+1:02d}": i % 10 for i in range(365)},
        )

        for format_type in OutputFormat:
            formatter = get_formatter(format_type)
            output = formatter.format(stats)

            assert output is not None
            assert len(output) > 0

    def test_json_roundtrip(self):
        """Test JSON output can be parsed back."""
        import json

        formatter = JSONFormatter()
        stats = create_stats()

        output = formatter.format(stats)
        data = json.loads(output)

        assert data["current_streak"] == stats.current_streak
        assert data["longest_streak"] == stats.longest_streak
        assert data["total_commits"] == stats.total_commits
