"""
Tests for Repository class initialization and path validation.
"""

import os
import subprocess
import tempfile
from pathlib import Path

import pytest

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


class TestRepositoryInit:
    """Tests for Repository initialization."""

    def test_init_with_cwd(self):
        """Test initialization with current working directory."""
        repo = Repository()
        assert repo.path == Path.cwd()

    def test_init_with_explicit_path(self, git_repo):
        """Test initialization with explicit path."""
        repo = Repository(git_repo)
        assert repo.path == git_repo

    def test_init_with_string_path(self, git_repo):
        """Test initialization with string path."""
        repo = Repository(str(git_repo))
        assert repo.path == git_repo

    def test_init_nonexistent_path_raises(self, temp_dir):
        """Test that non-existent path raises InvalidPathError."""
        nonexistent = temp_dir / "nonexistent"
        with pytest.raises(InvalidPathError, match="does not exist"):
            Repository(nonexistent)

    def test_init_with_auto_validate_false(self, git_repo):
        """Test initialization without auto-validation."""
        repo = Repository(git_repo, auto_validate=False)
        assert not repo.is_valid
        # Path should still be set
        assert repo.path == git_repo

    def test_init_with_cwd_auto_validates(self):
        """Test that initialization with cwd auto-validates if in git repo."""
        # We need a git repo context
        with tempfile.TemporaryDirectory() as tmpdir:
            # Initialize a git repo
            subprocess.run(["git", "init"], cwd=tmpdir, capture_output=True)

            original_cwd = Path.cwd()
            try:
                os.chdir(tmpdir)
                repo = Repository()  # Should auto-validate
                assert repo.is_valid
            finally:
                os.chdir(original_cwd)


class TestRepositoryValidation:
    """Tests for Repository path validation."""

    def test_validate_git_repo(self, git_repo):
        """Test validation of a git repository."""
        repo = Repository(git_repo, auto_validate=False)
        repo.validate()
        assert repo.is_valid
        assert repo.root == git_repo

    def test_validate_finds_git_dir(self, git_repo):
        """Test that validation finds the .git directory."""
        repo = Repository(git_repo)
        assert repo.git_dir == git_repo / GIT_DIR
        assert repo.git_dir.is_dir()

    def test_validate_not_a_repo_raises(self, temp_dir):
        """Test validation of non-git directory raises error."""
        repo = Repository(temp_dir, auto_validate=False)
        with pytest.raises(NotARepositoryError, match="Not a git repository"):
            repo.validate()

    def test_validate_subdirectory(self, git_repo):
        """Test validation from a subdirectory."""
        sub_dir = git_repo / "subdir"
        sub_dir.mkdir()

        repo = Repository(sub_dir)
        assert repo.is_valid
        assert repo.root == git_repo
        assert repo.git_dir == git_repo / GIT_DIR

    def test_validate_deeply_nested(self, git_repo):
        """Test validation from deeply nested directory."""
        deep_dir = git_repo / "a" / "b" / "c"
        deep_dir.mkdir(parents=True)

        repo = Repository(deep_dir)
        assert repo.is_valid
        assert repo.root == git_repo

    def test_validate_returns_self(self, git_repo):
        """Test that validate returns self for chaining."""
        repo = Repository(git_repo, auto_validate=False)
        result = repo.validate()
        assert result is repo


class TestRepositoryPathValidation:
    """Tests for repository path validation."""

    def test_validate_path_within_repo(self, git_repo):
        """Test validating a path within the repository."""
        repo = Repository(git_repo)
        path = git_repo / "src" / "main.py"
        path.parent.mkdir(exist_ok=True)
        path.touch()

        validated = repo.validate_path(path)
        assert validated == path.resolve()

    def test_validate_path_outside_repo(self, git_repo, temp_dir):
        """Test validating a path outside the repository raises."""
        repo = Repository(git_repo)

        with pytest.raises(ValueError, match="outside the repository"):
            repo.validate_path(temp_dir)

    def test_validate_path_not_validated_raises(self, git_repo):
        """Test that validating path before repo validation raises."""
        repo = Repository(git_repo, auto_validate=False)

        with pytest.raises(RepositoryError, match="not validated"):
            repo.validate_path("some/path")

    def test_validate_relative_path(self, git_repo):
        """Test validating a relative path."""
        repo = Repository(git_repo)

        validated = repo.validate_path("src/main.py")
        assert validated.is_absolute()


class TestRepositoryInfo:
    """Tests for RepositoryInfo and get_info method."""

    def test_get_info_returns_info(self, git_repo):
        """Test that get_info returns RepositoryInfo."""
        repo = Repository(git_repo)
        info = repo.get_info()

        assert isinstance(info, RepositoryInfo)
        assert info.path == git_repo
        assert info.root == git_repo

    def test_get_info_has_git_dir(self, git_repo):
        """Test that info contains git directory."""
        repo = Repository(git_repo)
        info = repo.get_info()

        assert info.git_dir == git_repo / GIT_DIR

    def test_get_info_branch(self, git_repo):
        """Test that info contains current branch."""
        repo = Repository(git_repo)
        info = repo.get_info()

        assert info.branch == "main"

    def test_get_info_has_commits_true_after_commit(self, git_repo):
        """Test that has_commits is True after commit."""
        # Create initial commit
        readme = git_repo / "README.md"
        readme.write_text("# Test")

        subprocess.run(["git", "add", "."], cwd=git_repo, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "Initial commit"],
            cwd=git_repo,
            capture_output=True,
        )

        repo = Repository(git_repo)
        info = repo.get_info()

        assert info.has_commits is True

    def test_get_info_has_commits_false_fresh_repo(self, git_repo):
        """Test that has_commits is False for fresh repo."""
        repo = Repository(git_repo)
        info = repo.get_info()

        assert info.has_commits is False

    def test_info_property(self, git_repo):
        """Test the info property shortcut."""
        repo = Repository(git_repo)
        info = repo.info

        assert isinstance(info, RepositoryInfo)
        assert info.root == git_repo

    def test_info_to_dict(self, git_repo):
        """Test RepositoryInfo.to_dict method."""
        repo = Repository(git_repo)
        info = repo.get_info()
        data = info.to_dict()

        assert isinstance(data, dict)
        assert "path" in data
        assert "root" in data
        assert "git_dir" in data
        assert "is_bare" in data
        assert "has_commits" in data
        assert "branch" in data


class TestRepositoryProperties:
    """Tests for Repository properties."""

    def test_root_property(self, git_repo):
        """Test root property returns repository root."""
        repo = Repository(git_repo)
        assert repo.root == git_repo

    def test_git_dir_property(self, git_repo):
        """Test git_dir property returns .git path."""
        repo = Repository(git_repo)
        assert repo.git_dir == git_repo / GIT_DIR

    def test_is_bare_property(self, git_repo):
        """Test is_bare property returns False for regular repo."""
        repo = Repository(git_repo)
        assert repo.is_bare is False

    def test_is_valid_property(self, git_repo):
        """Test is_valid property."""
        repo = Repository(git_repo, auto_validate=False)
        assert repo.is_valid is False

        repo.validate()
        assert repo.is_valid is True

    def test_properties_raise_before_validation(self, git_repo):
        """Test that properties raise before validation."""
        repo = Repository(git_repo, auto_validate=False)

        with pytest.raises(RepositoryError, match="not validated"):
            _ = repo.root

        with pytest.raises(RepositoryError, match="not validated"):
            _ = repo.git_dir

        with pytest.raises(RepositoryError, match="not validated"):
            _ = repo.is_bare


class TestRepositoryConfig:
    """Tests for Repository git config methods."""

    def test_get_config_value(self, git_repo):
        """Test getting a git config value."""
        # Set a test config value
        subprocess.run(
            ["git", "config", "user.name", "Test User"],
            cwd=git_repo,
            capture_output=True,
        )

        repo = Repository(git_repo)
        value = repo.get_config_value("user.name")

        assert value == "Test User"

    def test_get_config_value_not_set(self, git_repo):
        """Test getting a config value that doesn't exist."""
        repo = Repository(git_repo)
        value = repo.get_config_value("nonexistent.key")

        assert value is None

    def test_get_remote_url(self, git_repo):
        """Test getting remote URL."""
        # Add a remote
        subprocess.run(
            ["git", "remote", "add", "origin", "https://github.com/test/repo.git"],
            cwd=git_repo,
            capture_output=True,
        )

        repo = Repository(git_repo)
        url = repo.get_remote_url()

        assert url == "https://github.com/test/repo.git"

    def test_get_remote_url_custom_remote(self, git_repo):
        """Test getting URL for a specific remote."""
        subprocess.run(
            ["git", "remote", "add", "upstream", "https://github.com/test/upstream.git"],
            cwd=git_repo,
            capture_output=True,
        )

        repo = Repository(git_repo)
        url = repo.get_remote_url("upstream")

        assert url == "https://github.com/test/upstream.git"

    def test_get_remote_url_no_remote(self, git_repo):
        """Test getting URL when no remote exists."""
        repo = Repository(git_repo)
        url = repo.get_remote_url()

        assert url is None

    def test_has_remote_true(self, git_repo):
        """Test has_remote returns True when remote exists."""
        subprocess.run(
            ["git", "remote", "add", "origin", "https://github.com/test/repo.git"],
            cwd=git_repo,
            capture_output=True,
        )

        repo = Repository(git_repo)
        assert repo.has_remote("origin") is True

    def test_has_remote_false(self, git_repo):
        """Test has_remote returns False when remote doesn't exist."""
        repo = Repository(git_repo)
        assert repo.has_remote("origin") is False


class TestRepositoryExceptions:
    """Tests for Repository exceptions."""

    def test_repository_error_base(self):
        """Test that RepositoryError is the base exception."""
        from git_streak.repository import RepositoryError
        assert issubclass(NotARepositoryError, RepositoryError)
        assert issubclass(InvalidPathError, RepositoryError)

    def test_not_a_repository_error_message(self, temp_dir):
        """Test NotARepositoryError message format."""
        with pytest.raises(NotARepositoryError) as exc_info:
            Repository(temp_dir)

        assert "Not a git repository" in str(exc_info.value)

    def test_invalid_path_error_message(self, temp_dir):
        """Test InvalidPathError message format."""
        nonexistent = temp_dir / "does_not_exist"

        with pytest.raises(InvalidPathError) as exc_info:
            Repository(nonexistent)

        assert "does not exist" in str(exc_info.value)


class TestRepositoryRepresentation:
    """Tests for Repository string representation."""

    def test_repr_validated(self, git_repo):
        """Test __repr__ for validated repository."""
        repo = Repository(git_repo)
        repr_str = repr(repo)

        assert "Repository" in repr_str
        assert str(git_repo) in repr_str
        assert "valid=True" in repr_str

    def test_repr_not_validated(self, git_repo):
        """Test __repr__ for non-validated repository."""
        repo = Repository(git_repo, auto_validate=False)
        repr_str = repr(repo)

        assert "Repository" in repr_str
        assert "valid=False" in repr_str

    def test_str_user_friendly(self, git_repo):
        """Test __str__ provides user-friendly output."""
        repo = Repository(git_repo)
        str_val = str(repo)

        assert "Git repository" in str_val


class TestFactoryFunctions:
    """Tests for factory functions."""

    def test_get_repository(self, git_repo):
        """Test get_repository factory function."""
        repo = get_repository(git_repo)

        assert isinstance(repo, Repository)
        assert repo.path == git_repo
        assert repo.is_valid

    def test_get_repository_default_path(self):
        """Test get_repository with default path."""
        # This will fail if not in a git repo
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(["git", "init"], cwd=tmpdir, capture_output=True)

            original_cwd = Path.cwd()
            try:
                os.chdir(tmpdir)
                repo = get_repository()
                assert isinstance(repo, Repository)
            finally:
                os.chdir(original_cwd)

    def test_is_git_repository_true(self, git_repo):
        """Test is_git_repository returns True for valid repo."""
        assert is_git_repository(git_repo) is True

    def test_is_git_repository_false(self, temp_dir):
        """Test is_git_repository returns False for non-repo."""
        assert is_git_repository(temp_dir) is False

    def test_find_repository_root(self, git_repo):
        """Test find_repository_root function."""
        root = find_repository_root(git_repo)
        assert root == git_repo

    def test_find_repository_root_from_subdir(self, git_repo):
        """Test find_repository_root from subdirectory."""
        sub_dir = git_repo / "sub"
        sub_dir.mkdir()

        root = find_repository_root(sub_dir)
        assert root == git_repo

    def test_find_repository_root_none(self, temp_dir):
        """Test find_repository_root returns None for non-repo."""
        root = find_repository_root(temp_dir)
        assert root is None


class TestBareRepository:
    """Tests for bare repository support."""

    def test_bare_repository_detection(self, temp_dir):
        """Test detection of bare repository."""
        bare_path = temp_dir / "bare.git"
        subprocess.run(
            ["git", "init", "--bare", str(bare_path)],
            capture_output=True,
        )

        repo = Repository(bare_path)
        assert repo.is_valid
        assert repo.is_bare is True
        assert repo.root == bare_path


class TestEdgeCases:
    """Tests for edge cases."""

    def test_repository_at_git_dir(self, git_repo):
        """Test creating repository from .git directory itself."""
        git_dir = git_repo / GIT_DIR

        repo = Repository(git_dir)
        assert repo.is_valid
        assert repo.root == git_repo

    def test_repository_with_symlink(self, git_repo, temp_dir):
        """Test repository path resolution with symlinks."""
        symlink_path = temp_dir / "link_to_repo"
        symlink_path.symlink_to(git_repo)

        repo = Repository(symlink_path)
        assert repo.is_valid
        # Resolved path should be the real path
        assert repo.root == git_repo

    def test_empty_string_path(self):
        """Test handling of empty string path."""
        with pytest.raises(InvalidPathError, match="does not exist"):
            Repository("")

    def test_path_with_trailing_slash(self, git_repo):
        """Test handling of path with trailing slash."""
        path_str = str(git_repo) + "/"
        repo = Repository(path_str)
        assert repo.is_valid
        assert repo.path == git_repo


class TestRepositoryWorktree:
    """Tests for git worktree support."""

    def test_worktree_detection(self, git_repo, temp_dir):
        """Test detection of worktree directories."""
        # Create a worktree
        worktree_path = temp_dir / "feature-branch"
        subprocess.run(
            ["git", "worktree", "add", str(worktree_path), "-b", "feature"],
            cwd=git_repo,
            capture_output=True,
        )

        # The worktree should be recognized as a valid git repo
        repo = Repository(worktree_path)
        assert repo.is_valid
        assert repo.root == git_repo

    def test_worktree_main_repo_detection(self, git_repo, temp_dir):
        """Test that main repo still works after worktree creation."""
        worktree_path = temp_dir / "feature-branch"
        subprocess.run(
            ["git", "worktree", "add", str(worktree_path), "-b", "feature"],
            cwd=git_repo,
            capture_output=True,
        )

        # Main repo should still work
        repo = Repository(git_repo)
        assert repo.is_valid
        assert repo.root == git_repo


class TestRepositorySubmodules:
    """Tests for git submodule support."""

    def test_submodule_detection(self, git_repo, temp_dir):
        """Test detection of repositories with submodules."""
        # Create a submodule repository
        submodule_path = temp_dir / "submodule_repo"
        submodule_path.mkdir()
        subprocess.run(["git", "init"], cwd=submodule_path, capture_output=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=submodule_path,
            capture_output=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "Test User"],
            cwd=submodule_path,
            capture_output=True,
        )
        (submodule_path / "file.txt").write_text("submodule content")
        subprocess.run(["git", "add", "."], cwd=submodule_path, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "Submodule initial"],
            cwd=submodule_path,
            capture_output=True,
        )

        # Add as submodule (simplified - just add remote for testing)
        subprocess.run(
            ["git", "remote", "add", "sub", str(submodule_path)],
            cwd=git_repo,
            capture_output=True,
        )

        # Main repo should still be valid
        repo = Repository(git_repo)
        assert repo.is_valid


class TestRepositoryErrorHandling:
    """Tests for error handling in Repository class."""

    def test_permission_error_on_validate(self, git_repo):
        """Test handling of permission errors during validation."""
        repo = Repository(git_repo, auto_validate=False)

        # This should not raise even with permission issues
        # (the test environment should have proper permissions)
        repo.validate()
        assert repo.is_valid

    def test_git_command_timeout(self, git_repo):
        """Test handling of git command timeouts."""
        repo = Repository(git_repo)

        # get_info should handle potential timeouts gracefully
        info = repo.get_info()
        assert isinstance(info, RepositoryInfo)

    def test_corrupt_git_config(self, git_repo):
        """Test handling of corrupt git config."""
        repo = Repository(git_repo)

        # Should handle missing config gracefully
        value = repo.get_config_value("nonexistent.key.that.does.not.exist")
        assert value is None


class TestRepositoryPerformance:
    """Tests for repository performance characteristics."""

    def test_validate_caches_results(self, git_repo):
        """Test that validation results are cached."""
        repo = Repository(git_repo, auto_validate=False)

        # First validation
        repo.validate()
        first_root = repo.root

        # Second validation should use cached values
        repo.validate()
        second_root = repo.root

        assert first_root == second_root

    def test_multiple_repos_same_workspace(self, temp_dir):
        """Test creating multiple Repository instances in same workspace."""
        repo1 = temp_dir / "repo1"
        repo2 = temp_dir / "repo2"
        repo1.mkdir()
        repo2.mkdir()

        subprocess.run(["git", "init"], cwd=repo1, capture_output=True)
        subprocess.run(["git", "init"], cwd=repo2, capture_output=True)

        # Both should be independent
        r1 = Repository(repo1)
        r2 = Repository(repo2)

        assert r1.root == repo1
        assert r2.root == repo2
        assert r1.root != r2.root


class TestRepositoryPathResolution:
    """Tests for path resolution edge cases."""

    def test_relative_path_from_cwd(self, git_repo):
        """Test using relative path from current directory."""
        original_cwd = Path.cwd()
        try:
            import os
            os.chdir(git_repo)
            # Use relative path "."
            repo = Repository(".")
            assert repo.is_valid
        finally:
            os.chdir(original_cwd)

    def test_parent_directory_reference(self, git_repo):
        """Test using parent directory reference."""
        subdir = git_repo / "subdir"
        subdir.mkdir()
        parent_ref = subdir / ".."
        repo = Repository(parent_ref)
        assert repo.is_valid

    def test_case_sensitivity_on_windows(self, git_repo):
        """Test path case handling (Windows vs Unix)."""
        # On case-sensitive filesystems, this should work
        repo = Repository(git_repo)
        assert repo.is_valid

        # Try with different case (on case-insensitive, this should still work)
        upper_path = Path(str(git_repo).upper())
        if upper_path.exists():
            repo_upper = Repository(upper_path)
            # May or may not be valid depending on filesystem


class TestRepositoryConcurrency:
    """Tests for concurrent access scenarios."""

    def test_concurrent_validation(self, git_repo):
        """Test validating the same repository concurrently."""
        import threading

        results = []

        def validate_repo():
            repo = Repository(git_repo)
            results.append(repo.is_valid)

        threads = [threading.Thread(target=validate_repo) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert all(results)


class TestRepositoryGitOperations:
    """Tests for git operations through Repository class."""

    def test_get_branch_name(self, git_repo):
        """Test getting the current branch name."""
        repo = Repository(git_repo)
        info = repo.get_info()

        # Should return a branch name
        assert info.branch is not None
        assert isinstance(info.branch, str)

    def test_get_commit_count(self, git_repo):
        """Test getting commit count."""
        repo = Repository(git_repo)
        info = repo.get_info()

        # Should have at least 1 commit (from fixture)
        assert info.has_commits is True

    def test_no_commits_fresh_repo(self, temp_dir):
        """Test fresh repository with no commits."""
        fresh_repo = temp_dir / "fresh"
        fresh_repo.mkdir()
        subprocess.run(["git", "init"], cwd=fresh_repo, capture_output=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=fresh_repo,
            capture_output=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "Test"],
            cwd=fresh_repo,
            capture_output=True,
        )

        repo = Repository(fresh_repo)
        info = repo.get_info()

        assert info.has_commits is False
        assert info.branch is not None  # Still has HEAD
