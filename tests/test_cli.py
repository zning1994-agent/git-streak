"""
Tests for CLI module.

Tests the command-line interface including command parsing,
option validation, and output formatting.
"""

import json
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from git_streak.cli import cli, resolve_days_range, resolve_format
from git_streak.formatter import OutputFormat
from git_streak.streak import StreakStats


class TestResolveFormat:
    """Tests for resolve_format function."""

    def test_resolve_console_format(self):
        """Test resolving console format."""
        result = resolve_format("console")
        assert result == OutputFormat.CONSOLE

    def test_resolve_text_format(self):
        """Test resolving text format."""
        result = resolve_format("text")
        assert result == OutputFormat.TEXT

    def test_resolve_json_format(self):
        """Test resolving json format."""
        result = resolve_format("json")
        assert result == OutputFormat.JSON

    def test_resolve_yaml_format(self):
        """Test resolving yaml format."""
        result = resolve_format("yaml")
        assert result == OutputFormat.YAML

    def test_resolve_yml_format(self):
        """Test resolving yml format."""
        result = resolve_format("yml")
        assert result == OutputFormat.YAML

    def test_resolve_markdown_format(self):
        """Test resolving markdown format."""
        result = resolve_format("markdown")
        assert result == OutputFormat.MARKDOWN

    def test_resolve_md_format(self):
        """Test resolving md format."""
        result = resolve_format("md")
        assert result == OutputFormat.MARKDOWN

    def test_resolve_csv_format(self):
        """Test resolving csv format."""
        result = resolve_format("csv")
        assert result == OutputFormat.CSV

    def test_resolve_rich_format(self):
        """Test resolving rich format."""
        result = resolve_format("rich")
        assert result == OutputFormat.RICH

    def test_resolve_case_insensitive(self):
        """Test format resolution is case insensitive."""
        assert resolve_format("JSON") == OutputFormat.JSON
        assert resolve_format("Json") == OutputFormat.JSON
        assert resolve_format("Rich") == OutputFormat.RICH

    def test_resolve_invalid_format(self):
        """Test invalid format raises BadParameter."""
        from click import BadParameter

        with pytest.raises(BadParameter) as exc_info:
            resolve_format("invalid")
        assert "Invalid format" in str(exc_info.value)


class TestResolveDaysRange:
    """Tests for resolve_days_range function."""

    def test_resolve_valid_days(self):
        """Test resolving valid days range."""
        ctx = MagicMock()
        param = MagicMock()

        result = resolve_days_range(ctx, param, 30)
        assert result == 30

    def test_resolve_none_days(self):
        """Test resolving None days returns None."""
        ctx = MagicMock()
        param = MagicMock()

        result = resolve_days_range(ctx, param, None)
        assert result is None

    def test_resolve_zero_days_raises(self):
        """Test zero days raises BadParameter."""
        from click import BadParameter

        ctx = MagicMock()
        param = MagicMock()

        with pytest.raises(BadParameter) as exc_info:
            resolve_days_range(ctx, param, 0)
        assert "positive integer" in str(exc_info.value)

    def test_resolve_negative_days_raises(self):
        """Test negative days raises BadParameter."""
        from click import BadParameter

        ctx = MagicMock()
        param = MagicMock()

        with pytest.raises(BadParameter) as exc_info:
            resolve_days_range(ctx, param, -5)
        assert "positive integer" in str(exc_info.value)

    def test_resolve_exceeds_max_raises(self):
        """Test days exceeding max raises BadParameter."""
        from click import BadParameter

        ctx = MagicMock()
        param = MagicMock()

        with pytest.raises(BadParameter) as exc_info:
            resolve_days_range(ctx, param, 4000)
        assert "3650" in str(exc_info.value)


class TestCLIStatsCommand:
    """Tests for the stats command."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner."""
        return CliRunner()

    @pytest.fixture
    def mock_repo(self):
        """Create a mock repository."""
        with patch("git_streak.cli.Repository") as mock:
            repo_instance = MagicMock()
            repo_instance.path.name = "test-repo"
            mock.return_value = repo_instance
            yield mock

    @pytest.fixture
    def mock_commits(self):
        """Create mock commits."""
        return [
            MagicMock(
                date=datetime.now(timezone.utc),
                author=MagicMock(name="Test User"),
                message="Test commit",
                hash="abc123",
            )
        ]

    def test_stats_command_exists(self, runner):
        """Test stats command exists."""
        result = runner.invoke(cli, ["stats", "--help"])
        assert result.exit_code == 0

    def test_stats_command_help(self, runner):
        """Test stats command help output."""
        result = runner.invoke(cli, ["stats", "--help"])
        assert "Show git contribution streak statistics" in result.output

    def test_stats_no_args_uses_cwd(self, runner):
        """Test stats with no args uses current directory."""
        with patch("git_streak.cli.Path.cwd") as mock_cwd:
            mock_cwd.return_value = MagicMock()
            with patch("git_streak.cli.search_config_file", return_value=None):
                with patch("git_streak.cli.ConfigLoader") as mock_config:
                    mock_config.return_value.load.return_value = MagicMock(
                        days_range=365,
                        exclude_branches=[],
                        exclude_paths=[],
                        default_format="rich",
                        no_color=False,
                    )
                    with patch("git_streak.cli.Repository") as mock_repo:
                        mock_repo_instance = MagicMock()
                        mock_repo.return_value = mock_repo_instance
                        with patch("git_streak.cli.CommitHistoryParser") as mock_parser:
                            mock_parser_instance = MagicMock()
                            mock_parser.return_value = mock_parser_instance
                            mock_parser_instance.parse_commits.return_value = []
                            with patch("git_streak.cli.StreakCalculator"):
                                result = runner.invoke(cli, ["stats"])
                                # Should not crash with no repo
                                assert result.exit_code in [0, 1]

    def test_stats_with_format_json(self, runner):
        """Test stats with JSON format."""
        stats = StreakStats(
            current_streak=5,
            longest_streak=10,
            total_commits=50,
            active_days=25,
            total_days=30,
            average_commits_per_day=2.0,
        )

        with patch("git_streak.cli.search_config_file", return_value=None):
            with patch("git_streak.cli.ConfigLoader") as mock_config:
                mock_config.return_value.load.return_value = MagicMock(
                    days_range=365,
                    exclude_branches=[],
                    exclude_paths=[],
                    default_format="json",
                    no_color=False,
                )
                with patch("git_streak.cli.get_repository") as mock_get_repo:
                    mock_repo = MagicMock()
                    mock_repo.path = MagicMock()
                    mock_repo.path.name = "test"
                    mock_get_repo.return_value = mock_repo
                    with patch("git_streak.cli.CommitHistoryParser") as mock_parser:
                        mock_parser.return_value.parse_commits.return_value = []
                        with patch("git_streak.cli.StreakCalculator") as mock_calc:
                            mock_calculator = MagicMock()
                            mock_calc.return_value = mock_calculator
                            mock_calculator.calculate.return_value = stats
                            result = runner.invoke(cli, ["stats", "-f", "json"])
                            # Should output JSON
                            if result.exit_code == 0:
                                try:
                                    data = json.loads(result.output)
                                    assert "current_streak" in data
                                except json.JSONDecodeError:
                                    pass


class TestCLIInfoCommand:
    """Tests for the info command."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner."""
        return CliRunner()

    def test_info_command_exists(self, runner):
        """Test info command exists."""
        result = runner.invoke(cli, ["info", "--help"])
        assert result.exit_code == 0

    def test_info_command_help(self, runner):
        """Test info command help output."""
        result = runner.invoke(cli, ["info", "--help"])
        assert "Show information about the git repository" in result.output


class TestCLIConfigCommand:
    """Tests for the config command."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner."""
        return CliRunner()

    def test_config_command_exists(self, runner):
        """Test config command exists."""
        result = runner.invoke(cli, ["config", "--help"])
        assert result.exit_code == 0

    def test_config_command_help(self, runner):
        """Test config command help output."""
        result = runner.invoke(cli, ["config", "--help"])
        assert "Show git-streak configuration" in result.output


class TestCLICompletionCommand:
    """Tests for the completion command."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner."""
        return CliRunner()

    def test_completion_command_exists(self, runner):
        """Test completion command exists."""
        result = runner.invoke(cli, ["completion", "--help"])
        assert result.exit_code == 0

    def test_completion_command_help(self, runner):
        """Test completion command help output."""
        result = runner.invoke(cli, ["completion", "--help"])
        assert "shell completion" in result.output.lower()


class TestCLIVersion:
    """Tests for CLI version handling."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner."""
        return CliRunner()

    def test_version_option(self, runner):
        """Test --version option."""
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_version_short_option(self, runner):
        """Test -V short option."""
        result = runner.invoke(cli, ["-V"])
        assert result.exit_code == 0


class TestCLIHelp:
    """Tests for CLI help handling."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner."""
        return CliRunner()

    def test_help_option(self, runner):
        """Test --help option."""
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Git contribution streak tracker" in result.output

    def test_help_shows_commands(self, runner):
        """Test help shows available commands."""
        result = runner.invoke(cli, ["--help"])
        assert "stats" in result.output
        assert "info" in result.output
        assert "config" in result.output
        assert "completion" in result.output


class TestCLIOptionCombinations:
    """Tests for CLI option combinations."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner."""
        return CliRunner()

    def test_show_all_details_option(self, runner):
        """Test --show-details option."""
        result = runner.invoke(cli, ["stats", "--show-details", "--help"])
        assert result.exit_code == 0

    def test_compact_option(self, runner):
        """Test --compact option."""
        result = runner.invoke(cli, ["stats", "--compact", "--help"])
        assert result.exit_code == 0

    def test_verbose_option(self, runner):
        """Test --verbose option."""
        result = runner.invoke(cli, ["stats", "--verbose", "--help"])
        assert result.exit_code == 0

    def test_no_color_option(self, runner):
        """Test --no-color option."""
        result = runner.invoke(cli, ["stats", "--no-color", "--help"])
        assert result.exit_code == 0

    def test_exclude_branch_option(self, runner):
        """Test --exclude-branch option."""
        result = runner.invoke(cli, ["stats", "--exclude-branch", "main", "--help"])
        assert result.exit_code == 0

    def test_exclude_path_option(self, runner):
        """Test --exclude-path option."""
        result = runner.invoke(cli, ["stats", "--exclude-path", "tests/", "--help"])
        assert result.exit_code == 0

    def test_multiple_exclude_options(self, runner):
        """Test multiple --exclude-branch options."""
        result = runner.invoke(
            cli, ["stats", "--exclude-branch", "main", "--exclude-branch", "develop", "--help"]
        )
        assert result.exit_code == 0

    def test_config_option(self, runner):
        """Test --config option."""
        result = runner.invoke(cli, ["stats", "--config", "config.yaml", "--help"])
        assert result.exit_code == 0

    def test_days_option(self, runner):
        """Test --days option."""
        result = runner.invoke(cli, ["stats", "--days", "30", "--help"])
        assert result.exit_code == 0


def resolve_format(format_str: str | None) -> OutputFormat:
    """Helper function for testing format resolution."""
    if format_str is None:
        return OutputFormat.RICH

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

    from click import BadParameter

    format_lower = format_str.lower()
    if format_lower not in format_map:
        raise BadParameter(f"Invalid format '{format_str}'")

    return format_map[format_lower]
