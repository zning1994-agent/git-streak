"""
Configuration management for git-streak.

This module provides configuration loading and management functionality,
supporting YAML configuration files (.gitstreak.yaml).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterator

import yaml

if TYPE_CHECKING:
    from collections.abc import Callable


# Configuration file names to search for
CONFIG_FILE_NAMES = (".gitstreak.yaml", ".gitstreak.yml")


def search_config_file(start_path: str | Path | None = None) -> Path | None:
    """
    Search for configuration file by traversing up the directory tree.

    The search starts from start_path (defaults to current working directory)
    and traverses upward until a config file is found or the root is reached.

    Args:
        start_path: Starting directory for the search. Defaults to cwd.

    Returns:
        Path to the found configuration file, or None if not found.
    """
    if start_path is None:
        start_path = Path.cwd()
    else:
        start_path = Path(start_path).resolve()

    # Search from start_path upwards to root
    current = start_path
    while True:
        for config_name in CONFIG_FILE_NAMES:
            config_path = current / config_name
            if config_path.is_file():
                return config_path

        # Move to parent directory
        parent = current.parent
        if parent == current:
            # Reached root (parent equals current means we're at root)
            break
        current = parent

    return None


def get_config_search_paths() -> list[Path]:
    """
    Get a list of paths where configuration files should be searched.

    Returns:
        List of directory paths to search for configuration files.
    """
    paths = [Path.cwd()]

    # Add home directory if different from cwd
    home = Path.home()
    if home not in paths:
        paths.append(home)

    return paths


class ConfigLoader:
    """Loads and manages git-streak configuration from YAML files."""

    def __init__(self, config_path: str | Path | None = None):
        """
        Initialize the ConfigLoader.

        Args:
            config_path: Optional explicit path to config file.
                        If not provided, searches in standard locations.
        """
        self._explicit_path: Path | None = None
        if config_path is not None:
            self._explicit_path = Path(config_path)
        self._config: ConfigModel | None = None

    @property
    def explicit_path(self) -> Path | None:
        """Get the explicitly configured path."""
        return self._explicit_path

    @property
    def auto_search_path(self) -> Path | None:
        """
        Get the auto-discovered config file path.

        Searches from current working directory upwards to find
        .gitstreak.yaml or .gitstreak.yml configuration file.

        Returns:
            Path to the found configuration file, or None.
        """
        return search_config_file()

    @property
    def config_path(self) -> Path | None:
        """
        Get the resolved config file path.

        Priority:
        1. Explicit path (if provided during initialization)
        2. Auto-discovered path (searching from cwd upwards)

        Returns:
            Path to the configuration file, or None.
        """
        if self._explicit_path is not None:
            return self._explicit_path
        return self.auto_search_path

    def discover_configs(
        self,
        max_depth: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Discover all configuration files from cwd up to root.

        This method finds all .gitstreak.yaml/yml files in the
        directory hierarchy from current working directory up to root.
        Each configuration can inherit/override from parent directories.

        Args:
            max_depth: Maximum number of directories to traverse.

        Returns:
            List of configuration dictionaries, ordered from root to cwd.
            Earlier configs have lower priority (can be overridden).
        """
        configs: list[dict[str, Any]] = []

        current = Path.cwd()
        depth = 0

        while depth < max_depth:
            for config_name in CONFIG_FILE_NAMES:
                config_file = current / config_name
                if config_file.is_file():
                    try:
                        with open(config_file, "r", encoding="utf-8") as f:
                            data = yaml.safe_load(f)
                            if data:
                                configs.append(data)
                    except (yaml.YAMLError, OSError):
                        continue
                    break

            parent = current.parent
            if parent == current:
                break
            current = parent
            depth += 1

        return configs

    def load(self, override_path: str | Path | None = None) -> ConfigModel:
        """
        Load configuration from YAML file.

        Args:
            override_path: Optional path to override default search.

        Returns:
            ConfigModel instance with loaded configuration.

        Raises:
            FileNotFoundError: If explicit config file is not found.
            yaml.YAMLError: If YAML parsing fails.
        """
        config_path = override_path or self._explicit_path

        if config_path:
            path = Path(config_path)
            if path.exists():
                return self._load_from_path(path)
            elif override_path or self._explicit_path:
                # Only raise error if explicitly requested
                raise FileNotFoundError(f"Config file not found: {path}")

        # Try auto-discovery
        auto_path = self.auto_search_path
        if auto_path is not None:
            return self._load_from_path(auto_path)

        # Return default config if no file found
        self._config = ConfigModel()
        return self._config

    def _load_from_path(self, path: Path) -> ConfigModel:
        """
        Load configuration from a specific file path.

        Args:
            path: Path to the configuration file.

        Returns:
            ConfigModel instance with loaded configuration.
        """
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        self._config = self._parse_config(data)
        return self._config

    def _parse_config(self, data: dict[str, Any]) -> ConfigModel:
        """
        Parse configuration data into ConfigModel.

        Args:
            data: Raw configuration dictionary from YAML.

        Returns:
            Populated ConfigModel instance.
        """
        return ConfigModel(
            exclude_branches=self._get_list(data, "exclude_branches"),
            exclude_paths=self._get_list(data, "exclude_paths"),
            default_format=data.get("default_format", "rich"),
            days_range=data.get("days_range", 365),
            no_color=data.get("no_color", False),
            scan_recursive=data.get("scan_recursive", False),
            verbose=data.get("verbose", False),
        )

    def _get_list(self, data: dict[str, Any], key: str) -> list[str]:
        """
        Get a list value from configuration data.

        Args:
            data: Configuration dictionary.
            key: Key to look up.

        Returns:
            List of strings, or empty list if not found/not a list.
        """
        value = data.get(key)
        if isinstance(value, list):
            return [str(item) for item in value]
        elif isinstance(value, str):
            # Support comma-separated strings
            return [s.strip() for s in value.split(",") if s.strip()]
        return []

    @property
    def config(self) -> ConfigModel:
        """
        Get the loaded configuration.

        Returns:
            Current ConfigModel instance.

        Raises:
            RuntimeError: If config hasn't been loaded yet.
        """
        if self._config is None:
            raise RuntimeError(
                "Configuration not loaded. Call load() first."
            )
        return self._config

    def get_excluded_branches(self) -> set[str]:
        """Get set of excluded branches."""
        return set(self.config.exclude_branches)

    def get_excluded_paths(self) -> set[str]:
        """Get set of excluded file paths."""
        return set(self.config.exclude_paths)

    def should_exclude_branch(self, branch: str) -> bool:
        """Check if a branch should be excluded."""
        return branch in self.get_excluded_branches()

    def should_exclude_path(self, path: str) -> bool:
        """Check if a file path should be excluded."""
        excluded = self.get_excluded_paths()
        for pattern in excluded:
            if pattern in path or path.endswith(pattern):
                return True
        return False


def load_config(
    config_path: str | Path | None = None,
) -> ConfigModel:
    """
    Convenience function to load configuration.

    Args:
        config_path: Optional path to config file.

    Returns:
        Loaded ConfigModel instance.
    """
    loader = ConfigLoader(config_path)
    return loader.load()
