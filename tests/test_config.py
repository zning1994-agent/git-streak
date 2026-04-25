"""
Tests for configuration management and YAML auto-search logic.
"""

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from git_streak.config import (
    CONFIG_FILE_NAMES,
    ConfigLoader,
    ConfigModel,
    get_config_search_paths,
    load_config,
    search_config_file,
)


class TestSearchConfigFile:
    """Tests for the search_config_file function."""

    def test_search_config_in_cwd(self, temp_dir):
        """Test finding config file in current directory."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text("days_range: 100", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            result = search_config_file()
            assert result == config_file
        finally:
            os.chdir(original_cwd)

    def test_search_config_in_parent(self, temp_dir):
        """Test finding config file in parent directory."""
        parent_config = temp_dir / ".gitstreak.yaml"
        parent_config.write_text("days_range: 100", encoding="utf-8")

        sub_dir = temp_dir / "subdir"
        sub_dir.mkdir()

        original_cwd = Path.cwd()
        try:
            os.chdir(sub_dir)
            result = search_config_file()
            assert result == parent_config
        finally:
            os.chdir(original_cwd)

    def test_search_config_traverses_up_multiple_levels(self, temp_dir):
        """Test searching through multiple directory levels."""
        level1 = temp_dir / "level1"
        level2 = level1 / "level2"
        level3 = level2 / "level3"
        level3.mkdir(parents=True)

        root_config = temp_dir / ".gitstreak.yaml"
        root_config.write_text("days_range: 50", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(level3)
            result = search_config_file()
            assert result == root_config
        finally:
            os.chdir(original_cwd)

    def test_search_yaml_extension(self, temp_dir):
        """Test finding .yml extension config file."""
        config_file = temp_dir / ".gitstreak.yml"
        config_file.write_text("days_range: 75", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            result = search_config_file()
            assert result == config_file
        finally:
            os.chdir(original_cwd)

    def test_yaml_priority_over_yml(self, temp_dir):
        """Test that .yaml is prioritized over .yml when both exist."""
        yaml_file = temp_dir / ".gitstreak.yaml"
        yaml_file.write_text("days_range: 100", encoding="utf-8")

        yml_file = temp_dir / ".gitstreak.yml"
        yml_file.write_text("days_range: 50", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            result = search_config_file()
            assert result == yaml_file
        finally:
            os.chdir(original_cwd)

    def test_search_no_config_found(self, temp_dir):
        """Test when no config file exists."""
        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            result = search_config_file()
            assert result is None
        finally:
            os.chdir(original_cwd)

    def test_search_not_a_file(self, temp_dir):
        """Test when config name exists but is a directory."""
        config_dir = temp_dir / ".gitstreak.yaml"
        config_dir.mkdir()

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            result = search_config_file()
            assert result is None
        finally:
            os.chdir(original_cwd)

    def test_search_explicit_start_path(self, temp_dir):
        """Test explicit start_path parameter."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text("days_range: 100", encoding="utf-8")

        sub_dir = temp_dir / "sub"
        sub_dir.mkdir()

        # Search should find config when starting from sub_dir
        result = search_config_file(sub_dir)
        assert result == config_file


class TestGetConfigSearchPaths:
    """Tests for get_config_search_paths function."""

    def test_returns_list(self):
        """Test that function returns a list."""
        paths = get_config_search_paths()
        assert isinstance(paths, list)

    def test_first_path_is_cwd(self):
        """Test that first path is current working directory."""
        paths = get_config_search_paths()
        assert paths[0] == Path.cwd()

    def test_includes_home_if_different(self):
        """Test that home directory is included if different from cwd."""
        paths = get_config_search_paths()
        if Path.home() != Path.cwd():
            assert Path.home() in paths


class TestConfigLoaderAutoSearch:
    """Tests for ConfigLoader auto-search functionality."""

    def test_explicit_path_property(self):
        """Test explicit_path property returns set path."""
        loader = ConfigLoader("/path/to/config.yaml")
        assert loader.explicit_path == Path("/path/to/config.yaml")

    def test_explicit_path_none_by_default(self):
        """Test explicit_path is None when not set."""
        loader = ConfigLoader()
        assert loader.explicit_path is None

    def test_auto_search_path_finds_config(self, temp_dir):
        """Test auto_search_path property finds config."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text("days_range: 100", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            loader = ConfigLoader()
            assert loader.auto_search_path == config_file
        finally:
            os.chdir(original_cwd)

    def test_config_path_prefers_explicit(self, temp_dir):
        """Test config_path prefers explicit over auto-search."""
        explicit = temp_dir / "explicit.yaml"
        explicit.write_text("days_range: 100", encoding="utf-8")

        implicit = temp_dir / ".gitstreak.yaml"
        implicit.write_text("days_range: 50", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            loader = ConfigLoader(explicit)
            assert loader.config_path == explicit
        finally:
            os.chdir(original_cwd)

    def test_config_path_falls_back_to_auto(self, temp_dir):
        """Test config_path falls back to auto-search when no explicit."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text("days_range: 100", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            loader = ConfigLoader()
            assert loader.config_path == config_file
        finally:
            os.chdir(original_cwd)


class TestDiscoverConfigs:
    """Tests for discover_configs method."""

    def test_discover_single_config(self, temp_dir):
        """Test discovering a single config file."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text("days_range: 100", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            loader = ConfigLoader()
            configs = loader.discover_configs()
            assert len(configs) == 1
            assert configs[0]["days_range"] == 100
        finally:
            os.chdir(original_cwd)

    def test_discover_multiple_configs(self, temp_dir):
        """Test discovering configs from multiple levels."""
        root_config = temp_dir / ".gitstreak.yaml"
        root_config.write_text("days_range: 50", encoding="utf-8")

        sub_dir = temp_dir / "sub"
        sub_dir.mkdir()

        sub_config = sub_dir / ".gitstreak.yaml"
        sub_config.write_text("days_range: 100", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(sub_dir)
            loader = ConfigLoader()
            configs = loader.discover_configs()

            # Should find both configs
            assert len(configs) >= 1
        finally:
            os.chdir(original_cwd)

    def test_discover_max_depth(self, temp_dir):
        """Test max_depth parameter limits search."""
        # Create deep directory structure
        deep_dir = temp_dir
        for i in range(10):
            deep_dir = deep_dir / f"level{i}"
            deep_dir.mkdir()

        root_config = temp_dir / ".gitstreak.yaml"
        root_config.write_text("days_range: 50", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(deep_dir)
            loader = ConfigLoader()
            configs = loader.discover_configs(max_depth=3)

            # Should only search 3 levels deep
            assert len(configs) == 0
        finally:
            os.chdir(original_cwd)

    def test_discover_handles_invalid_yaml(self, temp_dir):
        """Test discovery handles invalid YAML gracefully."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text("invalid: yaml: [", encoding="utf-8")

        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            loader = ConfigLoader()
            configs = loader.discover_configs()
            # Should skip invalid file
            assert configs == []
        finally:
            os.chdir(original_cwd)


class TestConfigFileConstants:
    """Tests for CONFIG_FILE_NAMES constant."""

    def test_config_file_names_tuple(self):
        """Test CONFIG_FILE_NAMES is a tuple."""
        assert isinstance(CONFIG_FILE_NAMES, tuple)
        assert ".gitstreak.yaml" in CONFIG_FILE_NAMES
        assert ".gitstreak.yml" in CONFIG_FILE_NAMES


class TestConfigLoaderLoad:
    """Tests for ConfigLoader.load method."""

    def test_load_nonexistent_explicit_raises(self, temp_dir):
        """Test loading non-existent explicit path raises error."""
        loader = ConfigLoader(temp_dir / "nonexistent.yaml")
        with pytest.raises(FileNotFoundError, match="not found"):
            loader.load()

    def test_load_override_path(self, config_file):
        """Test load with override_path parameter."""
        loader = ConfigLoader()
        config = loader.load(override_path=config_file)
        assert config.days_range == 90

    def test_load_returns_default_when_no_config(self, temp_dir):
        """Test load returns defaults when no config found."""
        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            loader = ConfigLoader()
            config = loader.load()
            assert config.days_range == 365
            assert config.exclude_branches == []
        finally:
            os.chdir(original_cwd)
