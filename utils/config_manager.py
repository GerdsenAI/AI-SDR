#!/usr/bin/env python3
"""
Configuration Manager for AI-SDR
Handles loading, saving, and managing application configuration
"""
import os
import yaml
import json
from pathlib import Path
from typing import Any, Dict, Optional


class ConfigManager:
    """Manages application configuration"""

    def __init__(self, config_dir: str = "config", user_config: str = "user_config.yaml"):
        """
        Initialize configuration manager

        Args:
            config_dir: Directory containing config files
            user_config: User-specific config file name
        """
        self.config_dir = Path(config_dir)
        self.default_config_path = self.config_dir / "default_config.yaml"
        self.user_config_path = self.config_dir / user_config
        self.config: Dict[str, Any] = {}

        # Ensure config directory exists
        self.config_dir.mkdir(parents=True, exist_ok=True)

        # Load configuration
        self.load_config()

    def load_config(self) -> None:
        """Load configuration from default and user files"""
        # Load default config
        if self.default_config_path.exists():
            with open(self.default_config_path, 'r') as f:
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = self._get_default_config()
            self.save_default_config()

        # Override with user config if exists
        if self.user_config_path.exists():
            with open(self.user_config_path, 'r') as f:
                user_config = yaml.safe_load(f) or {}
                self._deep_update(self.config, user_config)

    def save_config(self, config: Optional[Dict] = None) -> None:
        """
        Save configuration to user config file

        Args:
            config: Configuration dict to save (uses current if None)
        """
        if config is not None:
            self.config = config

        with open(self.user_config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False, indent=2)

    def save_default_config(self) -> None:
        """Save default configuration"""
        with open(self.default_config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False, indent=2)

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation

        Args:
            key_path: Dot-separated path (e.g., 'sdr.sample_rate')
            default: Default value if key not found

        Returns:
            Configuration value
        """
        keys = key_path.split('.')
        value = self.config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default

        return value

    def set(self, key_path: str, value: Any) -> None:
        """
        Set configuration value using dot notation

        Args:
            key_path: Dot-separated path (e.g., 'sdr.sample_rate')
            value: Value to set
        """
        keys = key_path.split('.')
        config = self.config

        # Navigate to the parent dict
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]

        # Set the value
        config[keys[-1]] = value

    def _deep_update(self, base: Dict, update: Dict) -> None:
        """
        Deep update of nested dictionaries

        Args:
            base: Base dictionary to update
            update: Dictionary with updates
        """
        for key, value in update.items():
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                self._deep_update(base[key], value)
            else:
                base[key] = value

    def _get_default_config(self) -> Dict:
        """Get minimal default configuration"""
        return {
            'sdr': {
                'device': 'rtlsdr',
                'sample_rate': 2048000,
                'center_freq': 100000000,
                'gain': 'auto'
            },
            'ai': {
                'llm': {
                    'enabled': True,
                    'api_base': 'http://localhost:11434',
                    'default_model': 'llama2'
                }
            },
            'ui': {
                'theme': 'dark',
                'window': {
                    'width': 1400,
                    'height': 900
                }
            }
        }

    def export_json(self, filepath: str) -> None:
        """Export configuration to JSON file"""
        with open(filepath, 'w') as f:
            json.dump(self.config, f, indent=2)

    def import_json(self, filepath: str) -> None:
        """Import configuration from JSON file"""
        with open(filepath, 'r') as f:
            imported = json.load(f)
            self._deep_update(self.config, imported)

    def reset_to_defaults(self) -> None:
        """Reset configuration to defaults"""
        if self.default_config_path.exists():
            with open(self.default_config_path, 'r') as f:
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = self._get_default_config()


# Global configuration instance
_config_instance: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """Get global configuration instance"""
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigManager()
    return _config_instance
