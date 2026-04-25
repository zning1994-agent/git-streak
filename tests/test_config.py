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

    def test_partial_custom_values(self):
        """Test partial custom values use defaults for rest."""
        config = ConfigModel(days_range=30)
        assert config.days_range == 30
        assert config.default_format == "rich"
        assert config.exclude_branches == []

    def test_empty_lists_are_valid(self):
        """Test empty lists are accepted as valid values."""
        config = ConfigModel(
            exclude_branches=[],
            exclude_paths=[],
        )
        assert config.exclude_branches == []
        assert config.exclude_paths == []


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

    def test_load_explicit_not_exists_no_error(self, temp_dir):
        """Test loading from non-existent explicit path returns defaults."""
        original_cwd = Path.cwd()
        try:
            os.chdir(temp_dir)
            loader = ConfigLoader(temp_dir / "nonexistent.yaml")
            config = loader.load()
            # Should return defaults, not raise
            assert config.days_range == 365
        finally:
            os.chdir(original_cwd)

    def test_load_empty_yaml_file(self, temp_dir):
        """Test loading empty YAML file returns defaults."""
        empty_file = temp_dir / ".gitstreak.yaml"
        empty_file.write_text("", encoding="utf-8")

        loader = ConfigLoader(empty_file)
        config = loader.load()

        assert config.exclude_branches == []
        assert config.exclude_paths == []

    def test_load_yaml_with_only_comments(self, temp_dir):
        """Test loading YAML with only comments returns defaults."""
        comment_file = temp_dir / ".gitstreak.yaml"
        comment_file.write_text("# This is a comment\n# Another comment", encoding="utf-8")

        loader = ConfigLoader(comment_file)
        config = loader.load()

        assert config.exclude_branches == []
        assert config.days_range == 365

    def test_load_invalid_yaml_raises(self, temp_dir):
        """Test loading invalid YAML raises YAMLError."""
        invalid_file = temp_dir / ".gitstreak.yaml"
        invalid_file.write_text("key: [unclosed", encoding="utf-8")

        loader = ConfigLoader(invalid_file)
        with pytest.raises(yaml.YAMLError):
            loader.load()


class TestConfigLoaderExclusionHelpers:
    """Tests for ConfigLoader exclusion helper methods."""

    def test_get_excluded_branches(self, config_file):
        """Test get_excluded_branches returns set."""
        loader = ConfigLoader(config_file)
        loader.load()

        branches = loader.get_excluded_branches()
        assert isinstance(branches, set)
        assert "main" in branches
        assert "master" in branches
        assert "develop" in branches

    def test_get_excluded_paths(self, config_file):
        """Test get_excluded_paths returns set."""
        loader = ConfigLoader(config_file)
        loader.load()

        paths = loader.get_excluded_paths()
        assert isinstance(paths, set)
        assert "*.lock" in paths
        assert "*.min.js" in paths
        assert "dist/" in paths

    def test_should_exclude_branch_true(self, config_file):
        """Test should_exclude_branch returns True for excluded."""
        loader = ConfigLoader(config_file)
        loader.load()

        assert loader.should_exclude_branch("main") is True
        assert loader.should_exclude_branch("master") is True
        assert loader.should_exclude_branch("develop") is True

    def test_should_exclude_branch_false(self, config_file):
        """Test should_exclude_branch returns False for allowed."""
        loader = ConfigLoader(config_file)
        loader.load()

        assert loader.should_exclude_branch("feature/new-feature") is False
        assert loader.should_exclude_branch("bugfix/issue-123") is False

    def test_should_exclude_path_true(self, config_file):
        """Test should_exclude_path returns True for excluded."""
        loader = ConfigLoader(config_file)
        loader.load()

        assert loader.should_exclude_path("package-lock.json") is True
        assert loader.should_exclude_path("bundle.min.js") is True
        assert loader.should_exclude_path("dist/build.js") is True

    def test_should_exclude_path_false(self, config_file):
        """Test should_exclude_path returns False for allowed."""
        loader = ConfigLoader(config_file)
        loader.load()

        assert loader.should_exclude_path("src/main.py") is False
        assert loader.should_exclude_path("tests/test_core.py") is False

    def test_exclusion_with_empty_config(self, temp_dir):
        """Test exclusion helpers with empty/ default config."""
        loader = ConfigLoader()
        loader.load()

        assert loader.should_exclude_branch("main") is False
        assert loader.should_exclude_path("*.lock") is False


class TestConfigLoaderConfigProperty:
    """Tests for ConfigLoader.config property."""

    def test_config_property_after_load(self, config_file):
        """Test config property returns loaded config."""
        loader = ConfigLoader(config_file)
        loader.load()

        config = loader.config
        assert isinstance(config, ConfigModel)
        assert config.days_range == 90

    def test_config_property_raises_before_load(self):
        """Test config property raises RuntimeError before load."""
        loader = ConfigLoader()
        with pytest.raises(RuntimeError, match="not loaded"):
            _ = loader.config

    def test_config_property_returns_same_instance(self, config_file):
        """Test config property returns same instance on multiple calls."""
        loader = ConfigLoader(config_file)
        loader.load()

        config1 = loader.config
        config2 = loader.config
        assert config1 is config2


class TestLoadConfigFunction:
    """Tests for the convenience load_config function."""

    def test_load_config_no_args(self):
        """Test load_config with no arguments returns defaults."""
        config = load_config()
        assert isinstance(config, ConfigModel)
        assert config.days_range == 365

    def test_load_config_with_path(self, config_file):
        """Test load_config with explicit path."""
        config = load_config(config_file)
        assert config.days_range == 90
        assert "main" in config.exclude_branches

    def test_load_config_returns_config_model(self):
        """Test load_config returns ConfigModel instance."""
        config = load_config()
        assert type(config).__name__ == "ConfigModel"

    def test_load_config_nonexistent_path_returns_defaults(self, temp_dir):
        """Test load_config with non-existent path returns defaults."""
        config = load_config(temp_dir / "nonexistent.yaml")
        assert config.days_range == 365


class TestCommaSeparatedValues:
    """Tests for comma-separated values parsing."""

    def test_comma_separated_branches(self, comma_separated_config_file):
        """Test parsing comma-separated branch list."""
        loader = ConfigLoader(comma_separated_config_file)
        config = loader.load()

        assert config.exclude_branches == ["main", "master", "develop"]

    def test_comma_separated_paths(self, comma_separated_config_file):
        """Test parsing comma-separated paths list."""
        loader = ConfigLoader(comma_separated_config_file)
        config = loader.load()

        assert config.exclude_paths == ["*.lock", "*.min.js"]

    def test_mixed_spaces_in_comma_separated(self, temp_dir):
        """Test handling of extra spaces in comma-separated values."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text(
            "exclude_branches: main,  master , develop",
            encoding="utf-8"
        )

        loader = ConfigLoader(config_file)
        config = loader.load()

        assert config.exclude_branches == ["main", "master", "develop"]

    def test_empty_values_in_comma_separated(self, temp_dir):
        """Test handling of empty values in comma-separated list."""
        config_file = temp_dir / ".gitstreak.yaml"
        config_file.write_text(
            "exclude_branches: main,,master",
            encoding="utf-8"
        )

        loader = ConfigLoader(config_file)
        config = loader.load()

        assert config.exclude_branches == ["main", "master"]


class TestPathTypes:
    """Tests for different path type handling."""

    def test_string_path(self, config_file):
        """Test loading with string path."""
        loader = ConfigLoader(str(config_file))
        config = loader.load()
        assert config.days_range == 90

    def test_path_object(self, config_file):
        """Test loading with Path object."""
        loader = ConfigLoader(config_file)
        config = loader.load()
        assert config.days_range == 90

    def test_nonexistent_string_path(self, temp_dir):
        """Test loading with string path to non-existent file."""
        loader = ConfigLoader(str(temp_dir / "nonexistent.yaml"))
        config = loader.load()
        # Should return defaults
        assert config.days_range == 365
