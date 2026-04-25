"""
Configuration management for git-streak.

This module provides configuration loading and management functionality,
supporting YAML configuration files (.gitstreak.yaml).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ConfigModel:
    """Configuration data model."""

    # Repository settings
    exclude_branches: list[str] = field(default_factory=list)
    exclude_paths: list[str] = field(default_factory=list)

    # Output settings
    default_format: str = "rich"
    days_range: int = 365
    no_color: bool = False

    # Multi-repository settings
    scan_recursive: bool = False

    # Logging settings
    verbose: bool = False


class ConfigLoader:
    """Loads and manages git-streak configuration from YAML files."""

    CONFIG_FILE_NAME = ".gitstreak.yaml"
    CONFIG_FILE_ALT = ".gitstreak.yml"

    def __init__(self, config_path: str | Path | None = None):
        """
        Initialize the ConfigLoader.

        Args:
            config_path: Optional explicit path to config file.
                        If not provided, searches in standard locations.
        """
        self._config_path = config_path
        self._config: ConfigModel | None = None

    @property
    def config_path(self) -> Path | None:
        """Get the resolved config file path."""
        if self._config_path:
            return Path(self._config_path)

        # Search in standard locations
        search_paths = [
            Path.cwd(),
            Path.home(),
        ]

        for path in search_paths:
            config_file = path / self.CONFIG_FILE_NAME
            if config_file.exists():
                return config_file
            config_file_alt = path / self.CONFIG_FILE_ALT
            if config_file_alt.exists():
                return config_file_alt

        return None

    def load(self, override_path: str | Path | None = None) -> ConfigModel:
        """
        Load configuration from YAML file.

        Args:
            override_path: Optional path to override default search.

        Returns:
            ConfigModel instance with loaded configuration.

        Raises:
            FileNotFoundError: If config file is not found.
            yaml.YAMLError: If YAML parsing fails.
        """
        config_path = override_path or self._config_path

        if config_path:
            path = Path(config_path)
        else:
            path = self.config_path

        if path is None or not path.exists():
            # Return default config if no file found
            self._config = ConfigModel()
            return self._config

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
