"""
Configuration manager for the Speech-to-Text application.
Handles loading and validating configuration from YAML files and environment variables.
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional
from dotenv import load_dotenv

from .logger import get_logger


class ConfigManager:
    """Manages application configuration and settings."""
    
    def __init__(self, config_path: str = "config/settings.yaml"):
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = {}
        self.logger = get_logger("config_manager")
        self._load_config()
    
    def _load_config(self):
        """Load configuration from YAML file and environment variables."""
        try:
            # Load environment variables
            env_file = self.config_path.parent / "api_keys.env"
            if env_file.exists():
                load_dotenv(env_file)
                self.logger.info(f"Loaded environment variables from {env_file}")
            
            # Load YAML configuration
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as file:
                    self.config = yaml.safe_load(file) or {}
                self.logger.info(f"Loaded configuration from {self.config_path}")
            else:
                self.logger.warning(f"Configuration file not found: {self.config_path}")
                self.config = self._get_default_config()
            
            # Override with environment variables
            self._override_from_env()
            
            # Validate configuration
            self._validate_config()
            
        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}")
            self.config = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration if file loading fails."""
        return {
            'audio': {
                'sample_rate': 16000,
                'chunk_size': 1024,
                'channels': 1,
                'format': 'int16'
            },
            'speech': {
                'engine': 'whisper',
                'language': 'en-US',
                'timeout': 5.0
            },
            'tts': {
                'engine': 'pyttsx3',
                'voice': 'default',
                'rate': 150,
                'volume': 0.9
            },
            'hotkeys': {
                'activate': ['ctrl'],
                'deactivate': ['ctrl', 'shift', 'q']
            },
            'system': {
                'text_insertion_method': 'clipboard',
                'confirm_insertion': True
            },
            'logging': {
                'level': 'INFO',
                'file': 'speech_app.log'
            }
        }
    
    def _override_from_env(self):
        """Override configuration values with environment variables."""
        env_mappings = {
            'AZURE_SPEECH_SUBSCRIPTION_KEY': ('speech', 'azure', 'subscription_key'),
            'AZURE_SPEECH_REGION': ('speech', 'azure', 'region'),
            'GOOGLE_SPEECH_API_KEY': ('speech', 'google', 'api_key'),
            'ELEVENLABS_API_KEY': ('tts', 'elevenlabs', 'api_key'),
            'ELEVENLABS_VOICE_ID': ('tts', 'elevenlabs', 'voice_id'),
            'OPENAI_API_KEY': ('speech', 'openai', 'api_key')
        }
        
        for env_var, config_path in env_mappings.items():
            value = os.getenv(env_var)
            if value:
                self._set_nested_value(config_path, value)
    
    def _set_nested_value(self, path: tuple, value: Any):
        """Set a nested configuration value."""
        current = self.config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[path[-1]] = value
    
    def _validate_config(self):
        """Validate configuration values."""
        required_sections = ['audio', 'speech', 'tts', 'hotkeys', 'system']
        
        for section in required_sections:
            if section not in self.config:
                self.logger.warning(f"Missing required configuration section: {section}")
                self.config[section] = {}
        
        # Validate audio settings
        audio = self.config.get('audio', {})
        if not isinstance(audio.get('sample_rate'), int):
            audio['sample_rate'] = 16000
        if not isinstance(audio.get('chunk_size'), int):
            audio['chunk_size'] = 1024
        
        # Validate speech engine
        speech = self.config.get('speech', {})
        valid_engines = ['whisper', 'azure', 'google']
        if speech.get('engine') not in valid_engines:
            speech['engine'] = 'whisper'
            self.logger.warning(f"Invalid speech engine, defaulting to 'whisper'")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value using dot notation."""
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any):
        """Set configuration value using dot notation."""
        keys = key.split('.')
        current = self.config
        
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        current[keys[-1]] = value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """Get entire configuration section."""
        return self.config.get(section, {})
    
    def reload(self):
        """Reload configuration from files."""
        self._load_config()
    
    def save(self):
        """Save current configuration to YAML file."""
        try:
            # Ensure config directory exists
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as file:
                yaml.dump(self.config, file, default_flow_style=False, indent=2)
            
            self.logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            self.logger.error(f"Error saving configuration: {e}")
    
    def get_api_key(self, service: str) -> Optional[str]:
        """Get API key for a specific service."""
        key_mappings = {
            'azure': 'AZURE_SPEECH_SUBSCRIPTION_KEY',
            'google': 'GOOGLE_SPEECH_API_KEY',
            'elevenlabs': 'ELEVENLABS_API_KEY',
            'openai': 'OPENAI_API_KEY'
        }
        
        env_key = key_mappings.get(service)
        if env_key:
            return os.getenv(env_key)
        
        return None


# Global configuration instance
_config_manager: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """Get or create global configuration manager."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


def setup_config(config_path: str = "config/settings.yaml") -> ConfigManager:
    """Setup global configuration."""
    global _config_manager
    _config_manager = ConfigManager(config_path)
    return _config_manager
