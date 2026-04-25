"""
Test fixtures for git-streak tests.
"""

import os
import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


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
