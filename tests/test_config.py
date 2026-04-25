"""
Tests for configuration management.
"""

from pathlib import Path

import pytest
import yaml

from git_streak.config import ConfigLoader, ConfigModel, load_config


class TestConfigModel:
    """Tests for ConfigModel data class."""

    def test_default_values(self):
        """Test default configuration values."""
        config = ConfigModel()
        assert config.exclude_branches == []
        assert config.exclude_paths == []
        assert config.default_format == "rich"
        assert config.days_range == 365
        assert config.no_color is False
        assert config.scan_recursive is False
        assert config.verbose is False

    def test_custom_values(self):
        """Test custom configuration values."""
        config = ConfigModel(
            exclude_branches=["main", "develop"],
            exclude_paths=["*.lock"],
            default_format="json",
            days_range=90,
            no_color=True,
            scan_recursive=True,
            verbose=True,
        )
        assert config.exclude_branches == ["main", "develop"]
        assert config.exclude_paths == ["*.lock"]
        assert config.default_format == "json"
        assert config.days_range == 90
        assert config.no_color is True
        assert config.scan_recursive is True
        assert config.verbose is True


class TestConfigLoader:
    """Tests for ConfigLoader class."""

    def test_init_without_path(self):
        """Test initialization without explicit path."""
        loader = ConfigLoader()
        assert loader._config_path is None
        assert loader._config is None

    def test_init_with_path(self):
        """Test initialization with explicit path."""
        loader = ConfigLoader("/path/to/config.yaml")
        assert loader._config_path == Path("/path/to/config.yaml")

    def test_config_path_default_search(self, temp_dir):
        """Test config path search in current directory."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text("days_range: 100", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            import os

            os.chdir(temp_dir)
            loader = ConfigLoader()
            assert loader.config_path == config_file
        finally:
            os.chdir(original_cwd)

    def test_config_path_alt_extension(self, temp_dir):
        """Test config path search with .yml extension."""
        config_file = temp_dir / ".gitstreak.yml"
        config_file.write_text("days_range: 100", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            import os

            os.chdir(temp_dir)
            loader = ConfigLoader()
            assert loader.config_path == config_file
        finally:
            os.chdir(original_cwd)

    def test_config_path_not_found(self, temp_dir):
        """Test config path when no file exists."""
        original_cwd = Path.cwd()
        try:
            import os

            os.chdir(temp_dir)
            loader = ConfigLoader()
            assert loader.config_path is None
        finally:
            os.chdir(original_cwd)

    def test_load_from_file(self, config_file):
        """Test loading configuration from file."""
        loader = ConfigLoader(config_file)
        config = loader.load()

        assert config.exclude_branches == ["main", "master", "develop"]
        assert config.exclude_paths == ["*.lock", "*.min.js", "dist/"]
        assert config.default_format == "rich"
        assert config.days_range == 90
        assert config.no_color is False
        assert config.scan_recursive is True
        assert config.verbose is True

    def test_load_minimal_config(self, minimal_config_file):
        """Test loading minimal configuration."""
        loader = ConfigLoader(minimal_config_file)
        config = loader.load()

        assert config.exclude_branches == []
        assert config.exclude_paths == []
        assert config.default_format == "rich"
        assert config.days_range == 30
        assert config.no_color is False
        assert config.scan_recursive is False
        assert config.verbose is False

    def test_load_comma_separated(self, comma_separated_config_file):
        """Test loading comma-separated values."""
        loader = ConfigLoader(comma_separated_config_file)
        config = loader.load()

        assert config.exclude_branches == ["main", "master", "develop"]
        assert config.exclude_paths == ["*.lock", "*.min.js"]

    def test_load_nonexistent_file(self, temp_dir):
        """Test loading from non-existent file returns defaults."""
        loader = ConfigLoader(temp_dir / "nonexistent.yaml")
        config = loader.load()

        assert config.exclude_branches == []
        assert config.exclude_paths == []
        assert config.days_range == 365

    def test_load_empty_file(self, temp_dir):
        """Test loading from empty file returns defaults."""
        empty_file = temp_dir / ".gitstreak.yaml"
        empty_file.write_text("", encoding="utf-8")

        loader = ConfigLoader(empty_file)
        config = loader.load()

        assert config.exclude_branches == []
        assert config.exclude_paths == []

    def test_load_explicit_override(self, config_file, minimal_config_file):
        """Test loading with explicit path override."""
        loader = ConfigLoader(config_file)
        config = loader.load(override_path=minimal_config_file)

        # Should load from override path, not original
        assert config.days_range == 30

    def test_config_property_error(self):
        """Test accessing config before loading raises error."""
        loader = ConfigLoader()
        with pytest.raises(RuntimeError, match="not loaded"):
            _ = loader.config

    def test_get_excluded_branches(self, config_file):
        """Test getting excluded branches as set."""
        loader = ConfigLoader(config_file)
        loader.load()

        branches = loader.get_excluded_branches()
        assert isinstance(branches, set)
        assert "main" in branches
        assert "develop" in branches

    def test_get_excluded_paths(self, config_file):
        """Test getting excluded paths as set."""
        loader = ConfigLoader(config_file)
        loader.load()

        paths = loader.get_excluded_paths()
        assert isinstance(paths, set)
        assert "*.lock" in paths
        assert "dist/" in paths

    def test_should_exclude_branch(self, config_file):
        """Test branch exclusion check."""
        loader = ConfigLoader(config_file)
        loader.load()

        assert loader.should_exclude_branch("main") is True
        assert loader.should_exclude_branch("develop") is True
        assert loader.should_exclude_branch("feature/test") is False

    def test_should_exclude_path(self, config_file):
        """Test path exclusion check."""
        loader = ConfigLoader(config_file)
        loader.load()

        assert loader.should_exclude_path("package-lock.json") is True
        assert loader.should_exclude_path("app.min.js") is True
        assert loader.should_exclude_path("dist/index.js") is True
        assert loader.should_exclude_path("src/main.py") is False

    def test_parse_config_with_string_exclude_branches(self, temp_dir):
        """Test parsing config with string instead of list for exclude_branches."""
        config_path = temp_dir / ".gitstreak.yaml"
        config_path.write_text("exclude_branches: main", encoding="utf-8")

        loader = ConfigLoader(config_path)
        config = loader.load()

        assert config.exclude_branches == ["main"]

    def test_parse_config_with_invalid_yaml(self, temp_dir):
        """Test loading invalid YAML raises error."""
        config_path = temp_dir / ".gitstreak.yaml"
        config_path.write_text("invalid: yaml: content: [", encoding="utf-8")

        loader = ConfigLoader(config_path)
        with pytest.raises(yaml.YAMLError):
            loader.load()


class TestLoadConfigFunction:
    """Tests for the convenience load_config function."""

    def test_load_config_default(self):
        """Test load_config convenience function."""
        config = load_config()
        assert isinstance(config, ConfigModel)
        assert config.days_range == 365

    def test_load_config_with_path(self, config_file):
        """Test load_config with explicit path."""
        config = load_config(config_file)
        assert config.days_range == 90
        assert "main" in config.exclude_branches
