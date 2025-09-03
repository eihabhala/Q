import os
import json
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv

class ConfigManager:
    """Advanced configuration management system for DoDo AI Terminal Control"""
    
    def __init__(self, config_file: str = 'config.json', env_file: str = '.env'):
        self.config_file = config_file
        self.env_file = env_file
        self.config = {}
        self._load_config()
        
    def _load_config(self):
        """Load configuration from both JSON file and environment variables"""
        # Load environment variables
        load_dotenv(self.env_file)
        
        # Load JSON config
        try:
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            self.config = {}
            
        # Override with environment variables if they exist
        self._override_with_env()
        
    def _override_with_env(self):
        """Override config values with environment variables"""
        env_mappings = {
            'OPENAI_API_KEY': ['OPENAI_API_KEY'],
            'ANTHROPIC_API_KEY': ['ANTHROPIC_API_KEY'],
            'GOOGLE_API_KEY': ['GOOGLE_API_KEY'],
            'HUGGINGFACE_API_KEY': ['HUGGINGFACE_API_KEY'],
            'LOCAL_MODEL_ENDPOINT': ['LOCAL_MODEL_ENDPOINT'],
            'LOCAL_MODEL_NAME': ['LOCAL_MODEL_NAME'],
            'DEFAULT_MODEL': ['default_model'],
            'MAX_COMMAND_LENGTH': ['security', 'max_command_length'],
            'DANGEROUS_COMMANDS_ENABLED': ['security', 'dangerous_commands_enabled'],
            'COMMAND_TIMEOUT': ['security', 'command_timeout'],
            'MAX_RETRIES': ['security', 'max_retries'],
            'LOG_LEVEL': ['logging', 'log_level'],
            'LOG_FILE': ['logging', 'log_file'],
            'CHAT_JOURNAL_PATH': ['logging', 'chat_journal_path'],
            'ANALYTICS_ENABLED': ['logging', 'analytics_enabled'],
            'CNTB_PATH': ['cli_paths', 'cntb_path'],
            'KOYEB_PATH': ['cli_paths', 'koyeb_path'],
            'TRAE_CLI_PATH': ['cli_paths', 'trae_cli_path'],
            'GITHUB_PATH': ['cli_paths', 'github_path'],
            'CACHE_ENABLED': ['performance', 'cache_enabled'],
            'CACHE_EXPIRY': ['performance', 'cache_expiry'],
            'RATE_LIMIT': ['performance', 'rate_limit'],
            'CONCURRENT_REQUESTS': ['performance', 'concurrent_requests'],
            'THEME': ['ui', 'theme'],
            'ANIMATION_ENABLED': ['ui', 'animation_enabled'],
            'SOUND_ENABLED': ['ui', 'sound_enabled']
        }
        
        for env_var, config_path in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                self._set_nested_value(self.config, config_path, self._convert_type(value))
    
    def _set_nested_value(self, config: Dict, path: list, value: Any):
        """Set a nested configuration value"""
        for key in path[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[path[-1]] = value
    
    def _convert_type(self, value: str) -> Any:
        """Convert string values to appropriate types"""
        if value.lower() == 'true':
            return True
        elif value.lower() == 'false':
            return False
        elif value.isdigit():
            return int(value)
        try:
            return float(value)
        except ValueError:
            return value
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any):
        """Set a configuration value"""
        keys = key.split('.')
        config = self.config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
    
    def save(self):
        """Save configuration to file"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def get_api_key(self, provider: str) -> Optional[str]:
        """Get API key for a specific provider"""
        key_map = {
            'openai': 'OPENAI_API_KEY',
            'anthropic': 'ANTHROPIC_API_KEY',
            'google': 'GOOGLE_API_KEY'
        }
        return self.get(key_map.get(provider, ''))
    
    def is_secure_mode(self) -> bool:
        """Check if secure mode is enabled"""
        return not self.get('security.dangerous_commands_enabled', False)
    
    def get_cli_path(self, cli_name: str) -> Optional[str]:
        """Get CLI path for a specific tool"""
        return self.get(f'cli_paths.{cli_name}_path')
    
    def validate_config(self) -> list:
        """Validate configuration and return list of issues"""
        issues = []
        
        # Check required API keys
        if not self.get('OPENAI_API_KEY'):
            issues.append("OpenAI API key is required")
        
        # Validate numeric values
        numeric_configs = [
            ('security.max_command_length', 1, 10000),
            ('security.command_timeout', 1, 300),
            ('security.max_retries', 1, 10),
            ('performance.cache_expiry', 60, 86400),
            ('performance.rate_limit', 1, 1000),
            ('performance.concurrent_requests', 1, 20)
        ]
        
        for config_key, min_val, max_val in numeric_configs:
            value = self.get(config_key)
            if value is not None and not (min_val <= value <= max_val):
                issues.append(f"{config_key} must be between {min_val} and {max_val}")
        
        return issues
