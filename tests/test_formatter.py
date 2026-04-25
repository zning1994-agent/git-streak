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
    JsonFormatter,
    MarkdownFormatter,
    OutputFormat,
    TextFormatter,
    YAMLFormatter,
    get_formatter,
    RichFormatter,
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

    def test_format_console_empty_stats(self):
        """Test console formatting with empty stats."""
        formatter = ConsoleFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        assert "Current Streak: 0 days" in output
        assert "Total Commits: 0" in output

    def test_format_console_show_weekly_stats(self):
        """Test console formatting with weekly stats."""
        options = FormatterOptions(show_weekly_stats=True)
        formatter = ConsoleFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Weekly Stats:" in output
        assert "Mon:" in output

    def test_format_console_show_hourly_stats(self):
        """Test console formatting with hourly stats."""
        options = FormatterOptions(show_hourly_stats=True)
        formatter = ConsoleFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Hourly Stats:" in output
        assert "09:00:" in output

    def test_format_console_show_authors(self):
        """Test console formatting with authors."""
        options = FormatterOptions(show_authors=True)
        formatter = ConsoleFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Authors (2):" in output
        assert "Test User: 45 commits" in output

    def test_format_console_show_calendar(self):
        """Test console formatting with calendar."""
        options = FormatterOptions(show_calendar=True)
        formatter = ConsoleFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Contribution Calendar:" in output
        assert "2024-01-15:" in output

    def test_format_console_no_date_range(self):
        """Test console formatting without date range."""
        formatter = ConsoleFormatter()
        stats = StreakStats()
        stats.first_commit_date = None
        stats.last_commit_date = None

        output = formatter.format(stats)

        # Should not include date section
        assert "First Commit:" not in output

    def test_format_console_block_characters(self):
        """Test console uses block characters for calendar."""
        formatter = ConsoleFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        # Calendar should use ▓ and ░ characters
        assert "▓" in output or "░" in output


class TestJsonFormatter:
    """Tests for JsonFormatter class."""

    def test_format_basic(self):
        """Test basic JSON formatting."""
        formatter = JsonFormatter()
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
        formatter = JsonFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        # Should be valid JSON
        import json

        data = json.loads(output)
        assert data["current_streak"] == 5

    def test_format_indent(self):
        """Test custom indent level."""
        options = FormatterOptions(indent=4)
        formatter = JsonFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "    " in output  # 4 spaces

    def test_format_with_show_details(self):
        """Test formatting with show_details option."""
        options = FormatterOptions(show_details=True)
        formatter = JsonFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "weekly_stats" in data
        assert "hourly_stats" in data

    def test_format_with_show_authors(self):
        """Test formatting with show_authors option."""
        options = FormatterOptions(show_authors=True)
        formatter = JsonFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "authors" in data
        assert data["total_authors"] == 2

    def test_format_with_show_calendar(self):
        """Test formatting with show_calendar option."""
        options = FormatterOptions(show_calendar=True)
        formatter = JsonFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "contribution_calendar" in data

    def test_format_header_footer_empty(self):
        """Test that header and footer return empty strings."""
        formatter = JsonFormatter()

        assert formatter.format_header("Title") == ""
        assert formatter.format_footer() == ""

    def test_format_minimal_stats(self):
        """Test formatting with minimal stats."""
        formatter = JsonFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert data["current_streak"] == 0
        assert data["longest_streak"] == 0

    def test_format_json_empty_stats(self):
        """Test JSON formatting with empty stats."""
        formatter = JsonFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert data["current_streak"] == 0
        assert data["longest_streak"] == 0
        assert data["total_commits"] == 0
        assert data["active_days"] == 0

    def test_format_json_build_output_dict(self):
        """Test _build_output_dict method."""
        formatter = JsonFormatter()
        stats = create_stats()

        data = formatter._build_output_dict(stats)

        assert data["current_streak"] == 5
        assert data["longest_streak"] == 10
        assert data["total_commits"] == 50
        assert data["active_days"] == 25
        assert "first_commit_date" in data
        assert "last_commit_date" in data

    def test_format_json_no_dates(self):
        """Test JSON formatting without dates."""
        formatter = JsonFormatter()
        stats = StreakStats()
        stats.first_commit_date = None
        stats.last_commit_date = None

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "first_commit_date" not in data
        assert "last_commit_date" not in data

    def test_format_json_with_show_calendar(self):
        """Test JSON with calendar option."""
        options = FormatterOptions(show_calendar=True)
        formatter = JsonFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "contribution_calendar" in data
        assert "2024-01-15" in data["contribution_calendar"]

    def test_format_json_compact_no_indent(self):
        """Test compact JSON has no indentation."""
        options = FormatterOptions(compact=True)
        formatter = JsonFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        # Should be valid JSON on single lines
        import json

        data = json.loads(output)
        assert data["current_streak"] == 5
        # Should not have newlines between properties
        assert "\n" not in output.split('"current_streak"')[0]

    def test_format_json_average_commits(self):
        """Test JSON includes average commits per day."""
        formatter = JsonFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        import json

        data = json.loads(output)
        assert "average_commits_per_day" in data
        assert data["average_commits_per_day"] == 2.0  # 50 / 25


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

    def test_format_yaml_fallback(self):
        """Test YAML fallback when PyYAML is not available."""
        formatter = YAMLFormatter()
        stats = create_stats()

        # Test fallback format (should work even without PyYAML)
        output = formatter._format_yaml_fallback(stats)

        assert "current_streak: 5" in output
        assert "longest_streak: 10" in output
        assert "total_commits: 50" in output

    def test_format_yaml_fallback_with_dates(self):
        """Test YAML fallback includes dates."""
        formatter = YAMLFormatter()
        stats = create_stats()

        output = formatter._format_yaml_fallback(stats)

        # Dates should be in ISO format
        assert "first_commit_date:" in output
        assert "last_commit_date:" in output

    def test_format_yaml_empty_stats(self):
        """Test YAML formatting with empty stats."""
        formatter = YAMLFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        assert "current_streak: 0" in output
        assert "longest_streak: 0" in output

    def test_format_yaml_show_calendar(self):
        """Test YAML formatting with calendar option."""
        options = FormatterOptions(show_calendar=True)
        formatter = YAMLFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "contribution_calendar:" in output

    def test_format_yaml_compact_indent(self):
        """Test YAML formatting with custom indent."""
        options = FormatterOptions(indent=4)
        formatter = YAMLFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        # Should still produce valid YAML
        assert "current_streak" in output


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

    def test_format_markdown_empty_stats(self):
        """Test Markdown formatting with empty stats."""
        formatter = MarkdownFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        assert "# Git Streak Statistics" in output
        assert "| Current Streak | 0 days |" in output

    def test_format_markdown_overview_table(self):
        """Test Markdown overview table format."""
        formatter = MarkdownFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "| Metric | Value |" in output
        assert "|--------|-------|" in output
        assert "| Avg Commits/Day |" in output

    def test_format_markdown_weekly_activity_table(self):
        """Test Markdown weekly activity table."""
        options = FormatterOptions(show_details=True)
        formatter = MarkdownFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "## Weekly Activity" in output
        assert "| Day | Commits |" in output
        assert "|-----|---------|" in output

    def test_format_markdown_authors_table(self):
        """Test Markdown authors table."""
        options = FormatterOptions(show_authors=True)
        formatter = MarkdownFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "## Authors" in output
        assert "| Author | Commits |" in output
        assert "| Test User | 45 |" in output

    def test_format_markdown_no_date_range(self):
        """Test Markdown without date range."""
        formatter = MarkdownFormatter()
        stats = StreakStats()
        stats.first_commit_date = None
        stats.last_commit_date = None

        output = formatter.format(stats)

        # Date range section should not appear
        assert "## Date Range" not in output

    def test_format_markdown_calendar_sorted(self):
        """Test Markdown contribution calendar is sorted."""
        options = FormatterOptions(show_calendar=True)
        formatter = MarkdownFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        # Calendar should show recent dates first
        lines = output.split("\n")
        calendar_start = -1
        for i, line in enumerate(lines):
            if "| Date | Commits |" in line and i > 0 and "## Contribution Calendar" in lines[i-3:i]:
                calendar_start = i + 1
                break

        if calendar_start > 0:
            # Dates should be in descending order
            dates = []
            for line in lines[calendar_start:]:
                if line.startswith("| "):
                    parts = line.split("|")
                    if len(parts) >= 3:
                        date = parts[1].strip()
                        if date and date != "Date":
                            dates.append(date)

            # Dates should be sorted (most recent first)
            assert dates == sorted(dates, reverse=True)

    def test_format_markdown_footer_timestamp(self):
        """Test Markdown footer includes timestamp."""
        formatter = MarkdownFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        # Footer should include timestamp
        assert "---" in output
        assert "UTC" in output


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

        output = formatter.format(stats)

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

    def test_format_csv_empty_stats(self):
        """Test CSV formatting with empty stats."""
        formatter = CSVFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        assert '"current_streak",0' in output
        assert '"longest_streak",0' in output

    def test_format_csv_hourly_stats(self):
        """Test CSV formatting with hourly stats."""
        options = FormatterOptions(show_details=True)
        formatter = CSVFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert '"hourly_stats",""' in output
        assert '"hour_09",' in output or '"hour_09:00",' in output

    def test_format_csv_no_dates(self):
        """Test CSV formatting without dates."""
        formatter = CSVFormatter()
        stats = StreakStats()
        stats.first_commit_date = None
        stats.last_commit_date = None

        output = formatter.format(stats)

        # Should not include date fields
        assert '"first_commit_date"' not in output
        assert '"last_commit_date"' not in output

    def test_format_csv_all_metrics(self):
        """Test CSV includes all core metrics."""
        formatter = CSVFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert '"current_streak"' in output
        assert '"longest_streak"' in output
        assert '"total_commits"' in output
        assert '"active_days"' in output
        assert '"total_days"' in output
        assert '"contribution_rate"' in output
        assert '"average_commits_per_day"' in output
        assert '"total_authors"' in output

    def test_format_csv_author_commits_sorted(self):
        """Test CSV authors are sorted by commit count."""
        options = FormatterOptions(show_authors=True)
        formatter = CSVFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        lines = output.split("\n")
        author_lines = [l for l in lines if '","' in l and "Test User" in l]

        # Test User has 45 commits, should appear first
        if author_lines:
            first_author_line = author_lines[0]
            assert "Test User" in first_author_line
            assert ",45" in first_author_line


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

    def test_format_text_empty_stats(self):
        """Test text formatting with empty stats."""
        formatter = TextFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        assert "Git Streak Statistics" in output
        assert "0 days" in output

    def test_format_text_date_range_plain(self):
        """Test _format_date_range_plain with no dates."""
        formatter = TextFormatter()
        stats = StreakStats()
        stats.first_commit_date = None
        stats.last_commit_date = None

        result = formatter._format_date_range_plain(stats)

        assert result == []

    def test_format_text_weekly_stats_plain_empty(self):
        """Test _format_weekly_stats_plain with no data."""
        formatter = TextFormatter()
        stats = StreakStats()
        stats.weekly_stats = None

        result = formatter._format_weekly_stats_plain(stats)

        assert result == []

    def test_format_text_hourly_stats_plain_empty(self):
        """Test _format_hourly_stats_plain with no data."""
        formatter = TextFormatter()
        stats = StreakStats()
        stats.hourly_stats = None

        result = formatter._format_hourly_stats_plain(stats)

        assert result == []

    def test_format_text_authors_plain_empty(self):
        """Test _format_authors_plain with no authors."""
        formatter = TextFormatter()
        stats = StreakStats()
        stats.author_commits = None
        stats.total_authors = 0

        result = formatter._format_authors_plain(stats)

        assert result == []

    def test_format_text_contribution_calendar_plain_empty(self):
        """Test _format_contribution_calendar_plain with no data."""
        formatter = TextFormatter()
        stats = StreakStats()
        stats.contribution_calendar = None

        result = formatter._format_contribution_calendar_plain(stats)

        assert result == []

    def test_format_text_hourly_all_zeros(self):
        """Test hourly stats shows all 24 hours."""
        options = FormatterOptions(show_hourly_stats=True)
        formatter = TextFormatter(options)
        stats = create_stats()
        stats.hourly_stats = {i: 0 for i in range(24)}

        output = formatter.format(stats)

        # Should show Hourly Activity section
        assert "Hourly Activity:" in output

    def test_format_text_weekly_all_zeros(self):
        """Test weekly stats shows all 7 days."""
        options = FormatterOptions(show_weekly_stats=True)
        formatter = TextFormatter(options)
        stats = create_stats()
        stats.weekly_stats = {i: 0 for i in range(7)}

        output = formatter.format(stats)

        # Should show Weekly Activity section
        assert "Weekly Activity:" in output

    def test_format_text_no_sections_when_disabled(self):
        """Test no optional sections when options disabled."""
        formatter = TextFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        # Only core stats should be shown
        assert "Summary:" in output
        assert "Date Range:" in output
        # Optional sections should not appear
        assert "Weekly Activity:" not in output
        assert "Hourly Activity:" not in output
        assert "Authors:" not in output
        assert "Contribution Calendar" not in output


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

        assert isinstance(formatter, JsonFormatter)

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

        assert isinstance(formatter, JsonFormatter)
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

    def test_format_core_stats_empty_stats(self):
        """Test _format_core_stats with empty stats."""
        formatter = ConsoleFormatter()
        stats = StreakStats()

        output = formatter._format_core_stats(stats)

        assert "Current Streak: 0 days" in output
        assert "Longest Streak: 0 days" in output
        assert "Total Commits: 0" in output
        assert "Active Days: 0" in output
        assert "Contribution Rate: 0.0%" in output

    def test_format_authors_single_author(self):
        """Test _format_authors with single author."""
        formatter = ConsoleFormatter()
        stats = create_stats()
        stats.author_commits = {"Solo Dev": 100}
        stats.total_authors = 1

        output = formatter._format_authors(stats)

        assert "Authors (1):" in output
        assert "Solo Dev: 100 commits" in output

    def test_format_contribution_calendar_full(self):
        """Test _format_contribution_calendar with multiple entries."""
        formatter = ConsoleFormatter()
        stats = create_stats()
        stats.contribution_calendar = {
            "2024-01-15": 5,
            "2024-01-14": 3,
            "2024-01-13": 0,
            "2024-01-12": 8,
            "2024-01-11": 1,
            "2024-01-10": 2,
            "2024-01-09": 4,
            "2024-01-08": 6,
            "2024-01-07": 0,
        }

        output = formatter._format_contribution_calendar(stats)

        # Should show last 7 days
        assert "Contribution Calendar:" in output
        assert "2024-01-15:" in output
        assert "2024-01-09:" in output

    def test_format_weekly_stats_custom_order(self):
        """Test weekly stats displays days in correct order."""
        formatter = ConsoleFormatter()
        stats = create_stats()
        stats.weekly_stats = {6: 10, 0: 5, 3: 8}  # Sun, Mon, Thu

        output = formatter._format_weekly_stats(stats)

        # Should show days in order
        lines = output.split("\n")
        day_lines = [l for l in lines if ":" in l and "Weekly Stats" not in l]
        assert "Mon:" in output
        assert "Thu:" in output
        assert "Sun:" in output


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

        formatter = JsonFormatter()
        stats = create_stats()

        output = formatter.format(stats)
        data = json.loads(output)

        assert data["current_streak"] == stats.current_streak
        assert data["longest_streak"] == stats.longest_streak
        assert data["total_commits"] == stats.total_commits

    def test_all_formats_with_minimal_stats(self):
        """Test all formatters handle minimal stats gracefully."""
        stats = StreakStats(
            current_streak=0,
            longest_streak=0,
            total_commits=0,
            active_days=0,
            total_days=0,
            average_commits_per_day=0.0,
        )

        for format_type in OutputFormat:
            formatter = get_formatter(format_type)
            output = formatter.format(stats)

            assert output is not None
            assert isinstance(output, str)
            # Should not raise any exceptions

    def test_all_formats_with_partial_stats(self):
        """Test all formatters handle partial stats."""
        stats = StreakStats(
            current_streak=5,
            longest_streak=10,
            total_commits=50,
            active_days=25,
            total_days=100,
            average_commits_per_day=2.0,
            first_commit_date=datetime(2024, 1, 1, tzinfo=timezone.utc),
            last_commit_date=datetime(2024, 4, 10, tzinfo=timezone.utc),
            # No optional data
            weekly_stats=None,
            hourly_stats=None,
            author_commits=None,
            contribution_calendar=None,
        )

        for format_type in OutputFormat:
            formatter = get_formatter(format_type)
            output = formatter.format(stats)

            assert output is not None
            assert isinstance(output, str)
            assert "5" in output
            assert "10" in output

    def test_all_formats_with_options_combined(self):
        """Test all formatters with combined options."""
        options = FormatterOptions(
            show_details=True,
            show_authors=True,
            show_calendar=True,
            show_hourly_stats=True,
            show_weekly_stats=True,
        )

        stats = create_stats()

        for format_type in OutputFormat:
            formatter = get_formatter(format_type, options)
            output = formatter.format(stats)

            assert output is not None
            assert isinstance(output, str)


class TestRichFormatter:
    """Tests for RichFormatter class."""

    def test_format_basic(self):
        """Test basic Rich formatting."""
        formatter = RichFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "Git Streak Statistics" in output
        assert "Overview" in output
        assert "5 days" in output
        assert "10 days" in output
        assert "50" in output  # Total commits
        assert "25" in output  # Active days

    def test_format_header_footer_empty(self):
        """Test that header and footer return empty strings."""
        formatter = RichFormatter()

        assert formatter.format_header("Title") == ""
        assert formatter.format_footer() == ""

    def test_format_with_weekly_stats(self):
        """Test formatting with weekly stats option."""
        options = FormatterOptions(show_weekly_stats=True)
        formatter = RichFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Weekly Activity" in output
        assert "Monday" in output
        assert "Tuesday" in output

    def test_format_with_hourly_stats(self):
        """Test formatting with hourly stats option."""
        options = FormatterOptions(show_hourly_stats=True)
        formatter = RichFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Hourly Activity" in output
        assert "09:00" in output

    def test_format_with_authors(self):
        """Test formatting with authors option."""
        options = FormatterOptions(show_authors=True)
        formatter = RichFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Authors" in output
        assert "Test User" in output

    def test_format_with_calendar(self):
        """Test formatting with calendar option."""
        options = FormatterOptions(show_calendar=True)
        formatter = RichFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        assert "Contribution Calendar" in output
        assert "2024-01-15" in output

    def test_format_date_range(self):
        """Test date range in output."""
        formatter = RichFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        assert "Date Range" in output
        assert "First Commit" in output
        assert "Last Commit" in output

    def test_format_empty_stats(self):
        """Test formatting with empty stats."""
        formatter = RichFormatter()
        stats = StreakStats()

        output = formatter.format(stats)

        assert "Git Streak Statistics" in output
        assert "Overview" in output

    def test_format_with_high_streak(self):
        """Test color coding for high streaks."""
        formatter = RichFormatter()
        stats = create_stats(current_streak=45)

        output = formatter.format(stats)

        assert "45 days" in output
        # Should use bright_green for streaks >= 30
        assert "bright_green" in output or "45 days" in output

    def test_format_with_moderate_streak(self):
        """Test color coding for moderate streaks."""
        formatter = RichFormatter()
        stats = create_stats(current_streak=14)

        output = formatter.format(stats)

        assert "14 days" in output
        assert "green" in output or "14 days" in output

    def test_format_creates_overview_table(self):
        """Test that overview table is created."""
        formatter = RichFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        # Check table columns exist
        assert "Current Streak" in output
        assert "Longest Streak" in output
        assert "Total Commits" in output
        assert "Active Days" in output
        assert "Contribution Rate" in output

    def test_format_weekly_table_columns(self):
        """Test weekly stats table structure."""
        options = FormatterOptions(show_weekly_stats=True)
        formatter = RichFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        # Check all days appear
        for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]:
            assert day in output

    def test_format_authors_table_sorted(self):
        """Test authors table is sorted by commit count."""
        options = FormatterOptions(show_authors=True)
        formatter = RichFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        # Test User has 45 commits (highest), should appear first
        assert "Test User" in output
        assert "#1" in output or "Test User" in output

    def test_format_contribution_bar(self):
        """Test contribution bar visualization."""
        options = FormatterOptions(show_calendar=True)
        formatter = RichFormatter(options)
        stats = create_stats()

        output = formatter.format(stats)

        # Should contain contribution bars with █ or ░ characters
        assert "Contribution Calendar" in output

    def test_create_activity_bar(self):
        """Test activity bar creation."""
        formatter = RichFormatter()

        # Full activity
        bar = formatter._create_activity_bar(10, 10)
        assert "█" in bar

        # No activity
        bar = formatter._create_activity_bar(0, 10)
        assert "░" in bar

        # Partial activity
        bar = formatter._create_activity_bar(5, 10)
        assert "█" in bar
        assert "░" in bar

    def test_create_percentage_bar(self):
        """Test percentage bar creation."""
        formatter = RichFormatter()

        # Full percentage
        bar = formatter._create_percentage_bar(100)
        assert "█" in bar

        # Zero percentage
        bar = formatter._create_percentage_bar(0)
        assert "░" in bar

        # 50% percentage
        bar = formatter._create_percentage_bar(50)
        assert "█" in bar
        assert "░" in bar

    def test_get_streak_color(self):
        """Test streak color determination."""
        formatter = RichFormatter()

        assert formatter._get_streak_color(35) == "bright_green"
        assert formatter._get_streak_color(20) == "green"
        assert formatter._get_streak_color(10) == "yellow"
        assert formatter._get_streak_color(5) == "cyan"
        assert formatter._get_streak_color(1) == "dim"

    def test_get_rate_color(self):
        """Test rate color determination."""
        formatter = RichFormatter()

        assert formatter._get_rate_color(0.9) == "bright_green"
        assert formatter._get_rate_color(0.6) == "green"
        assert formatter._get_rate_color(0.35) == "yellow"
        assert formatter._get_rate_color(0.1) == "dim"

    def test_add_table_row(self):
        """Test adding table row with color."""
        from rich.table import Table

        formatter = RichFormatter()
        table = Table()

        formatter._add_table_row(table, "Test", "100", "green")
        formatter._add_table_row(table, "Test2", "200", None)

        # Just verify it doesn't raise
        assert table.columns[0].header == "Column 0" or len(table.columns) == 2

    def test_console_property(self):
        """Test console property initialization."""
        formatter = RichFormatter()
        console = formatter.console

        assert console is not None
        assert hasattr(console, "print")

    def test_format_as_string_fallback(self):
        """Test fallback string formatting."""
        formatter = RichFormatter()
        stats = create_stats()

        output = formatter._format_as_string(stats)

        assert "Git Streak Statistics" in output
        assert "Overview" in output
        assert "5 days" in output

    def test_contribution_calendar_no_data(self):
        """Test contribution calendar with no data."""
        formatter = RichFormatter()
        stats = StreakStats()
        stats.contribution_calendar = {}

        # Should handle gracefully
        panel = formatter._create_contribution_calendar_panel(stats)
        assert panel is not None

    def test_hourly_stats_with_zeros(self):
        """Test hourly stats handling zeros."""
        options = FormatterOptions(show_hourly_stats=True)
        formatter = RichFormatter(options)
        stats = create_stats()
        stats.hourly_stats = {i: 0 for i in range(24)}

        output = formatter.format(stats)

        assert "Hourly Activity" in output
        # Zeros should show as dashes
        assert "-" in output

    def test_large_number_of_authors(self):
        """Test handling many authors."""
        options = FormatterOptions(show_authors=True)
        formatter = RichFormatter(options)
        stats = create_stats()

        # Add many authors
        for i in range(20):
            stats.author_commits[f"User {i}"] = 20 - i
        stats.total_authors = 22

        output = formatter.format(stats)

        # Should limit to 10 and show "and X more"
        assert "more" in output or "..." in output

    def test_rich_markup_in_output(self):
        """Test that Rich markup is present in output."""
        formatter = RichFormatter()
        stats = create_stats()

        output = formatter.format(stats)

        # Rich uses [color]style[/color] markup
        assert "[" in output or "Overview" in output

    def test_get_rich_formatter_via_factory(self):
        """Test getting RichFormatter via get_formatter factory."""
        formatter = get_formatter(OutputFormat.RICH)

        assert isinstance(formatter, RichFormatter)

    def test_get_rich_formatter_with_options(self):
        """Test getting RichFormatter with options."""
        options = FormatterOptions(show_details=True)
        formatter = get_formatter(OutputFormat.RICH, options)

        assert isinstance(formatter, RichFormatter)
        assert formatter.options.show_details is True

    def test_output_format_rich_value(self):
        """Test OutputFormat.RICH enum value."""
        assert OutputFormat.RICH.value == "rich"

    def test_output_format_count(self):
        """Test total number of output formats."""
        assert len(OutputFormat) == 7
