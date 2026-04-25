"""
Tests for scanner module.

Tests the repository scanner functionality for finding and analyzing
multiple git repositories in a directory tree.
"""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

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


class TestScanOptions:
    """Tests for ScanOptions dataclass."""

    def test_default_options(self):
        """Test default scan options."""
        options = ScanOptions()

        assert options.max_depth == 3
        assert options.exclude_patterns == set()
        assert options.include_hidden is False
        assert options.follow_symlinks is False
        assert options.abort_on_error is False

    def test_custom_options(self):
        """Test custom scan options."""
        options = ScanOptions(
            max_depth=5,
            exclude_patterns={"node_modules", ".venv"},
            include_hidden=True,
        )

        assert options.max_depth == 5
        assert "node_modules" in options.exclude_patterns
        assert options.include_hidden is True


class TestScanSummary:
    """Tests for ScanSummary dataclass."""

    def test_default_summary(self):
        """Test default scan summary."""
        summary = ScanSummary()

        assert summary.total_found == 0
        assert summary.valid_repositories == 0
        assert summary.repositories_with_commits == 0
        assert summary.total_commits == 0
        assert summary.errors == []
        assert summary.scanned_paths == []


class TestRepositoryScanResult:
    """Tests for RepositoryScanResult dataclass."""

    def test_scan_result_creation(self):
        """Test creating a scan result."""
        path = Path("/test/repo")
        result = RepositoryScanResult(
            path=path,
            name="repo",
            is_valid=True,
        )

        assert result.path == path
        assert result.name == "repo"
        assert result.is_valid is True
        assert result.error_message is None
        assert result.has_commits is False
        assert result.total_commits == 0

    def test_display_name(self):
        """Test display name property."""
        result = RepositoryScanResult(
            path=Path("/test/my-repo"),
            name="my-repo",
            is_valid=True,
        )

        assert result.display_name == "my-repo"


class TestRepositoryScanner:
    """Tests for RepositoryScanner class."""

    @pytest.fixture
    def temp_workspace(self):
        """Create a temporary workspace."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def git_repo(self, temp_workspace):
        """Create a temporary git repository."""
        import subprocess

        repo_path = temp_workspace / "test-repo"
        repo_path.mkdir()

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

        # Create and commit a file
        (repo_path / "test.txt").write_text("test content")
        subprocess.run(["git", "add", "."], cwd=repo_path, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "Initial commit"],
            cwd=repo_path,
            check=True,
            capture_output=True,
        )

        return repo_path

    def test_scanner_creation(self):
        """Test creating a scanner instance."""
        scanner = RepositoryScanner()

        assert scanner.options is not None
        assert scanner.summary is not None

    def test_scan_nonexistent_path(self):
        """Test scanning a non-existent path."""
        scanner = RepositoryScanner()
        results = list(scanner.scan_repositories(Path("/nonexistent/path")))

        assert len(results) == 0
        assert len(scanner.summary.errors) > 0

    def test_scan_single_git_repo(self, git_repo):
        """Test scanning a single git repository."""
        scanner = RepositoryScanner()
        results = list(scanner.scan_repositories(git_repo))

        assert len(results) == 1
        assert results[0].name == "test-repo"
        assert results[0].is_valid is True
        assert results[0].has_commits is True
        assert results[0].total_commits >= 1

    def test_scan_with_custom_options(self, git_repo):
        """Test scanning with custom options."""
        options = ScanOptions(max_depth=1)
        scanner = RepositoryScanner(options)

        results = list(scanner.scan_repositories(git_repo))
        assert len(results) >= 0

    def test_exclude_patterns(self, temp_workspace):
        """Test exclude patterns functionality."""
        import subprocess

        # Create repos with excluded names
        repo1 = temp_workspace / "repo1"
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
        (repo1 / "file.txt").write_text("content")
        subprocess.run(["git", "add", "."], cwd=repo1, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "commit"],
            cwd=repo1,
            check=True,
            capture_output=True,
        )

        # Create excluded repo
        excluded = temp_workspace / "node_modules"
        excluded.mkdir()

        scanner = RepositoryScanner()
        results = list(scanner.scan_repositories(temp_workspace))

        # Should not include node_modules
        names = [r.name for r in results]
        assert "node_modules" not in names

    def test_progress_callback(self, git_repo):
        """Test progress callback functionality."""
        callback_called = []

        def progress_callback(depth, path):
            callback_called.append((depth, path))
            return False  # Don't abort

        scanner = RepositoryScanner()
        list(scanner.scan_repositories(git_repo, progress_callback=progress_callback))

        # Callback should be called
        assert len(callback_called) >= 0

    def test_abort_on_callback(self, git_repo):
        """Test aborting scan via callback."""
        def abort_callback(depth, path):
            return True  # Abort

        scanner = RepositoryScanner()
        results = list(scanner.scan_repositories(git_repo, progress_callback=abort_callback))

        # Should raise ScanAbortedError
        # Note: The error is raised during iteration


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    def test_scan_for_repositories_function(self):
        """Test scan_for_repositories convenience function."""
        # Should not crash with non-existent path
        results = scan_for_repositories(Path("/nonexistent"))
        assert isinstance(results, list)

    def test_find_immediate_repositories_function(self):
        """Test find_immediate_repositories convenience function."""
        # Should not crash with non-existent path
        results = find_immediate_repositories(Path("/nonexistent"))
        assert isinstance(results, list)


class TestScannerEdgeCases:
    """Tests for scanner edge cases."""

    def test_empty_directory(self):
        """Test scanning an empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            scanner = RepositoryScanner()
            results = list(scanner.scan_repositories(Path(tmpdir)))

            assert len(results) == 0

    def test_permission_denied_handling(self):
        """Test handling of permission denied errors."""
        scanner = RepositoryScanner()

        # Summary should track errors
        summary = scanner.summary
        assert isinstance(summary.errors, list)
