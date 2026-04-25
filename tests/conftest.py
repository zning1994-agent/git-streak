"""
Test fixtures for git-streak tests.
"""

import os
import subprocess
import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def git_repo(temp_dir):
    """Create a temporary git repository for tests."""
    repo_path = temp_dir / "test_repo"
    repo_path.mkdir()

    # Initialize git repository
    subprocess.run(["git", "init"], cwd=repo_path, capture_output=True)

    # Configure git user for commits
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo_path,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=repo_path,
        capture_output=True,
    )

    # Create initial commit
    readme = repo_path / "README.md"
    readme.write_text("# Test Repository")
    subprocess.run(["git", "add", "."], cwd=repo_path, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Initial commit"],
        cwd=repo_path,
        capture_output=True,
    )

    yield repo_path


@pytest.fixture
def config_file(temp_dir):
    """Create a sample config file."""
    config_path = temp_dir / ".gitstreak.yaml"
    content = """
exclude_branches:
  - main
  - master
  - develop

exclude_paths:
  - "*.lock"
  - "*.min.js"
  - "dist/"

default_format: rich
days_range: 90
no_color: false
scan_recursive: true
verbose: true
"""
    config_path.write_text(content, encoding="utf-8")
    return config_path


@pytest.fixture
def minimal_config_file(temp_dir):
    """Create a minimal config file."""
    config_path = temp_dir / ".gitstreak.yaml"
    content = """
days_range: 30
"""
    config_path.write_text(content, encoding="utf-8")
    return config_path


@pytest.fixture
def comma_separated_config_file(temp_dir):
    """Create a config file with comma-separated values."""
    config_path = temp_dir / ".gitstreak.yaml"
    content = """
exclude_branches: main, master, develop
exclude_paths: "*.lock", "*.min.js"
"""
    config_path.write_text(content, encoding="utf-8")
    return config_path
