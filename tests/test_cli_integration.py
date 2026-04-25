"""
Integration tests for CLI module.

Tests the complete CLI workflow including command parsing,
option validation, multi-repository support, and output formatting.
"""

import json
import os
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from git_streak.cli import cli


class TestCLIIntegration:
    """Integration tests for CLI commands."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner with isolated filesystem."""
        return CliRunner(mix_stderr=False)

    @pytest.fixture
    def temp_git_repo(self):
        """Create a temporary git repository with some commits."""
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)

            # Initialize git repo
            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.com"],
                cwd=repo_path,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "Test User"],
                cwd=repo_path,
                check=True,
                capture_output=True,
            )

            # Create a file and commit
            test_file = repo_path / "test.txt"
            test_file.write_text("test content")

            subprocess.run(
                ["git", "add", "."],
                cwd=repo_path,
                check=True,
                capture_output=True,
            )
            subprocess.run.run(
                ["git", "commit", "-m", "Initial commit"],
                cwd=repo_path,
                check=True,
                capture_output=True,
            )

            yield repo_path

    @pytest.fixture
    def temp_multi_repo(self):
        """Create multiple git repositories in a workspace."""
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)

            # Create repo1
            repo1 = workspace / "repo1"
            repo1.mkdir()
            subprocess.run(["git", "init"], cwd=repo1, check=True, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.com"],
                cwd=repo1,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "Test User"],
                cwd=repo1,
                check=True,
                capture_output=True,
            )
            (repo1 / "file.txt").write_text("repo1 content")
            subprocess.run(["git", "add", "."], cwd=repo1, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "Initial commit"],
                cwd=repo1,
                check=True,
                capture_output=True,
            )

            # Create repo2
            repo2 = workspace / "repo2"
            repo2.mkdir()
            subprocess.run(["git", "init"], cwd=repo2, check=True, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.com"],
                cwd=repo2,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "Test User"],
                cwd=repo2,
                check=True,
                capture_output=True,
            )
            (repo2 / "file.txt").write_text("repo2 content")
            subprocess.run(["git", "add", "."], cwd=repo2, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "Initial commit"],
                cwd=repo2,
                check=True,
                capture_output=True,
            )

            # Create non-git directory
            non_git = workspace / "non-git-dir"
            non_git.mkdir()
            (non_git / "file.txt").write_text("not a git repo")

            yield workspace


class TestCLIStatsCommandIntegration(TestCLIIntegration):
    """Integration tests for stats command."""

    def test_stats_command_with_real_repo(self, runner, temp_git_repo):
        """Test stats command with a real git repository."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo)])

        # Should succeed
        assert result.exit_code == 0

        # Output should contain streak info
        assert "Git Streak" in result.output or "Streak" in result.output

    def test_stats_command_json_format(self, runner, temp_git_repo):
        """Test stats command with JSON output format."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-f", "json"])

        assert result.exit_code == 0

        # Try to parse as JSON
        try:
            data = json.loads(result.output)
            assert "current_streak" in data or "total_commits" in data
        except json.JSONDecodeError:
            pytest.fail("Output is not valid JSON")

    def test_stats_command_text_format(self, runner, temp_git_repo):
        """Test stats command with text output format."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-f", "text"])

        assert result.exit_code == 0

        # Text output should be plain text
        assert len(result.output) > 0
        # Should not contain rich formatting tags
        assert "[" not in result.output or "Streak" in result.output

    def test_stats_command_csv_format(self, runner, temp_git_repo):
        """Test stats command with CSV output format."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-f", "csv"])

        assert result.exit_code == 0

        # CSV output should contain metric,value header
        assert "metric" in result.output.lower() or "current_streak" in result.output.lower()

    def test_stats_command_markdown_format(self, runner, temp_git_repo):
        """Test stats command with Markdown output format."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-f", "markdown"])

        assert result.exit_code == 0

        # Markdown output should contain markdown syntax
        assert "#" in result.output or "Overview" in result.output

    def test_stats_command_verbose_mode(self, runner, temp_git_repo):
        """Test stats command with verbose output."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-v"])

        assert result.exit_code == 0

        # Verbose output should contain progress messages
        assert "Analyzing" in result.output or "Done" in result.output

    def test_stats_command_with_days_option(self, runner, temp_git_repo):
        """Test stats command with custom days range."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-d", "30"])

        assert result.exit_code == 0

    def test_stats_command_with_exclude_branch(self, runner, temp_git_repo):
        """Test stats command with branch exclusion."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "--exclude-branch", "main"])

        assert result.exit_code == 0

    def test_stats_command_nonexistent_path(self, runner):
        """Test stats command with non-existent path."""
        result = runner.invoke(cli, ["stats", "/nonexistent/path"])

        # Should fail
        assert result.exit_code != 0

    def test_stats_command_show_weekly(self, runner, temp_git_repo):
        """Test stats command with weekly stats."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "--show-weekly"])

        assert result.exit_code == 0

    def test_stats_command_show_authors(self, runner, temp_git_repo):
        """Test stats command with author stats."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "--show-authors"])

        assert result.exit_code == 0

    def test_stats_command_show_details(self, runner, temp_git_repo):
        """Test stats command with all details."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "--show-details"])

        assert result.exit_code == 0


class TestCLIAllFlagIntegration(TestCLIIntegration):
    """Integration tests for --all flag (multi-repository support)."""

    def test_all_flag_finds_multiple_repos(self, runner, temp_multi_repo):
        """Test --all flag finds multiple repositories."""
        result = runner.invoke(cli, ["stats", str(temp_multi_repo), "--all"])

        assert result.exit_code == 0

        # Should mention found repositories
        output_lower = result.output.lower()
        assert "repo1" in output_lower or "repo2" in output_lower or "repository" in output_lower

    def test_all_flag_with_json_format(self, runner, temp_multi_repo):
        """Test --all flag with JSON output."""
        result = runner.invoke(cli, ["stats", str(temp_multi_repo), "--all", "-f", "json"])

        assert result.exit_code == 0

        # Try to parse as JSON
        try:
            data = json.loads(result.output)
            # Should have aggregated data
            assert isinstance(data, dict)
        except json.JSONDecodeError:
            pytest.fail("Output is not valid JSON")

    def test_all_flag_with_max_depth(self, runner, temp_multi_repo):
        """Test --all flag with custom max depth."""
        result = runner.invoke(cli, ["stats", str(temp_multi_repo), "--all", "--max-depth", "2"])

        assert result.exit_code == 0

    def test_all_flag_with_exclude_repo(self, runner, temp_multi_repo):
        """Test --all flag with repository exclusion."""
        result = runner.invoke(
            cli,
            ["stats", str(temp_multi_repo), "--all", "--exclude-repo", "repo1"],
        )

        assert result.exit_code == 0

    def test_all_flag_verbose_mode(self, runner, temp_multi_repo):
        """Test --all flag with verbose output."""
        result = runner.invoke(cli, ["stats", str(temp_multi_repo), "--all", "-v"])

        assert result.exit_code == 0

        # Should show progress for each repo
        assert "Processing" in result.output or "repository" in result.output.lower()

    def test_all_flag_empty_workspace(self, runner):
        """Test --all flag with no git repositories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)
            # Create only non-git directories
            (workspace / "dir1").mkdir()
            (workspace / "dir2").mkdir()

            result = runner.invoke(cli, ["stats", str(workspace), "--all"])

            # Should complete but find no repos
            assert result.exit_code == 0


class TestCLIInfoCommandIntegration(TestCLIIntegration):
    """Integration tests for info command."""

    def test_info_command_with_real_repo(self, runner, temp_git_repo):
        """Test info command with a real git repository."""
        result = runner.invoke(cli, ["info", str(temp_git_repo)])

        assert result.exit_code == 0

        # Should show repository info
        assert "Repository" in result.output or "test-repo" in result.output

    def test_info_command_nonexistent_path(self, runner):
        """Test info command with non-existent path."""
        result = runner.invoke(cli, ["info", "/nonexistent/path"])

        # Should fail
        assert result.exit_code != 0


class TestCLIConfigCommandIntegration(TestCLIIntegration):
    """Integration tests for config command."""

    def test_config_command(self, runner):
        """Test config command displays configuration info."""
        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0

        # Should show configuration file names
        assert "Configuration" in result.output or ".gitstreak" in result.output


class TestCLICompletionCommandIntegration(TestCLIIntegration):
    """Integration tests for completion command."""

    def test_completion_command(self, runner):
        """Test completion command displays setup instructions."""
        result = runner.invoke(cli, ["completion"])

        assert result.exit_code == 0

        # Should show shell completion instructions
        assert "bash" in result.output.lower() or "zsh" in result.output.lower()


class TestCLIHelpIntegration(TestCLIIntegration):
    """Integration tests for CLI help."""

    def test_global_help(self, runner):
        """Test global --help shows all commands."""
        result = runner.invoke(cli, ["--help"])

        assert result.exit_code == 0
        assert "stats" in result.output
        assert "info" in result.output
        assert "config" in result.output
        assert "completion" in result.output

    def test_stats_help(self, runner):
        """Test stats --help shows all options."""
        result = runner.invoke(cli, ["stats", "--help"])

        assert result.exit_code == 0
        assert "--format" in result.output
        assert "--days" in result.output
        assert "--show-weekly" in result.output
        assert "--show-details" in result.output
        assert "--all" in result.output
        assert "--max-depth" in result.output
        assert "--exclude-repo" in result.output


class TestCLIVersionIntegration(TestCLIIntegration):
    """Integration tests for version handling."""

    def test_version_option(self, runner):
        """Test --version option."""
        result = runner.invoke(cli, ["--version"])

        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_short_version_option(self, runner):
        """Test -V short option."""
        result = runner.invoke(cli, ["-V"])

        assert result.exit_code == 0


class TestCLIOutputFormats(TestCLIIntegration):
    """Integration tests for all output formats."""

    @pytest.fixture
    def runner(self):
        """Create a CLI runner."""
        return CliRunner()

    @pytest.mark.parametrize("format_type", ["console", "text", "json", "yaml", "markdown", "csv", "rich"])
    def test_all_output_formats(self, runner, temp_git_repo, format_type):
        """Test that all output formats work correctly."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-f", format_type])

        # Each format should succeed
        assert result.exit_code == 0, f"Format {format_type} failed: {result.output}"
        assert len(result.output) > 0, f"Format {format_type} produced no output"


class TestCLIErrorHandling(TestCLIIntegration):
    """Integration tests for CLI error handling."""

    def test_invalid_format_handling(self, runner, temp_git_repo):
        """Test handling of invalid format option."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-f", "invalid_format"])

        # Should fail with appropriate error
        assert result.exit_code != 0
        assert "invalid" in result.output.lower() or "Invalid" in result.output

    def test_invalid_days_handling(self, runner, temp_git_repo):
        """Test handling of invalid days option."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-d", "0"])

        # Should fail with appropriate error
        assert result.exit_code != 0

    def test_negative_days_handling(self, runner, temp_git_repo):
        """Test handling of negative days option."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-d", "-5"])

        # Should fail with appropriate error
        assert result.exit_code != 0

    def test_exceeds_max_days_handling(self, runner, temp_git_repo):
        """Test handling of days exceeding maximum."""
        result = runner.invoke(cli, ["stats", str(temp_git_repo), "-d", "5000"])

        # Should fail with appropriate error
        assert result.exit_code != 0


class TestCLIEdgeCases(TestCLIIntegration):
    """Integration tests for edge cases."""

    def test_empty_repository(self, runner):
        """Test handling of repository with no commits."""
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)

            # Initialize git repo but no commits
            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.com"],
                cwd=repo_path,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "Test User"],
                cwd=repo_path,
                check=True,
                capture_output=True,
            )

            result = runner.invoke(cli, ["stats", str(repo_path)])

            # Should handle gracefully
            assert result.exit_code == 0

    def test_nested_git_directories(self, runner):
        """Test handling of nested git repositories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)

            # Create outer repo
            outer = workspace / "outer"
            outer.mkdir()
            subprocess.run(["git", "init"], cwd=outer, check=True, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.com"],
                cwd=outer,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "Test User"],
                cwd=outer,
                check=True,
                capture_output=True,
            )
            (outer / "file.txt").write_text("outer content")
            subprocess.run(["git", "add", "."], cwd=outer, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "Outer commit"],
                cwd=outer,
                check=True,
                capture_output=True,
            )

            result = runner.invoke(cli, ["stats", str(workspace), "--all"])

            # Should handle nested structure
            assert result.exit_code == 0


class TestCLIMultipleOptionCombinations(TestCLIIntegration):
    """Integration tests for multiple option combinations."""

    def test_combined_format_and_verbose(self, runner, temp_git_repo):
        """Test combining format and verbose options."""
        result = runner.invoke(
            cli,
            ["stats", str(temp_git_repo), "-f", "json", "-v"],
        )

        assert result.exit_code == 0

    def test_combined_all_with_multiple_options(self, runner, temp_multi_repo):
        """Test combining --all with multiple options."""
        result = runner.invoke(
            cli,
            [
                "stats",
                str(temp_multi_repo),
                "--all",
                "-f",
                "json",
                "--max-depth",
                "2",
                "-v",
            ],
        )

        assert result.exit_code == 0

    def test_combined_show_options(self, runner, temp_git_repo):
        """Test combining multiple show options."""
        result = runner.invoke(
            cli,
            [
                "stats",
                str(temp_git_repo),
                "--show-weekly",
                "--show-authors",
                "--show-hourly",
            ],
        )

        assert result.exit_code == 0
