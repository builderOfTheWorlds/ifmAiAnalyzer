"""
Configuration loader for IFM DB Discovery service.
Handles YAML configuration with environment variable substitution.
"""
import os
import re
import yaml
from pathlib import Path
from typing import Any, Dict
import logging

logger = logging.getLogger(__name__)


class Config:
    """Configuration wrapper with attribute-style access"""
    
    def __init__(self, config_dict: Dict[str, Any]):
        self._config = config_dict
        self._flatten_config(config_dict)
    
    def _flatten_config(self, d: Dict[str, Any], parent_key: str = ''):
        """Recursively convert dict to attributes"""
        for key, value in d.items():
            attr_key = f"{parent_key}.{key}" if parent_key else key
            
            if isinstance(value, dict):
                # Create nested Config object
                setattr(self, key, Config(value))
            else:
                setattr(self, key, value)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get config value by key with default"""
        return getattr(self, key, default)
    
    def __getitem__(self, key: str) -> Any:
        """Dictionary-style access"""
        return getattr(self, key)
    
    def __contains__(self, key: str) -> bool:
        """Check if key exists"""
        return hasattr(self, key)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert back to dictionary"""
        return self._config


def load_yaml_file(file_path: Path) -> Dict[str, Any]:
    """Load YAML file"""
    if not file_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {file_path}")
    
    with open(file_path, 'r') as f:
        return yaml.safe_load(f)


def substitute_env_vars(config: Any) -> Any:
    """
    Recursively substitute environment variables in configuration.
    Supports formats:
    - ${VAR_NAME}
    - ${VAR_NAME:default_value}
    """
    if isinstance(config, dict):
        return {k: substitute_env_vars(v) for k, v in config.items()}
    elif isinstance(config, list):
        return [substitute_env_vars(item) for item in config]
    elif isinstance(config, str):
        # Pattern: ${VAR_NAME} or ${VAR_NAME:default}
        pattern = r'\$\{([^}:]+)(?::([^}]*))?\}'
        
        def replacer(match):
            var_name = match.group(1)
            default_value = match.group(2)
            return os.environ.get(var_name, default_value if default_value is not None else match.group(0))
        
        return re.sub(pattern, replacer, config)
    else:
        return config


def merge_configs(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Deep merge two configuration dictionaries"""
    result = base.copy()
    
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_configs(result[key], value)
        else:
            result[key] = value
    
    return result


def get_config() -> Config:
    """
    Load configuration from YAML files.
    Loads config.yaml and optionally config.docker.yaml if in Docker environment.
    """
    # Determine config directory
    if os.environ.get('DOCKER_ENV'):
        config_dir = Path('/app/config')
    else:
        # Development: relative to this file
        config_dir = Path(__file__).parent.parent.parent / 'config'
    
    # Load base config
    base_config_path = config_dir / 'config.yaml'
    logger.debug(f"Loading base config from: {base_config_path}")
    
    if not base_config_path.exists():
        raise FileNotFoundError(f"Base configuration not found: {base_config_path}")
    
    config_dict = load_yaml_file(base_config_path)
    
    # Load Docker overrides if in Docker environment
    if os.environ.get('DOCKER_ENV'):
        docker_config_path = config_dir / 'config.docker.yaml'
        if docker_config_path.exists():
            logger.debug(f"Loading Docker config from: {docker_config_path}")
            docker_config = load_yaml_file(docker_config_path)
            config_dict = merge_configs(config_dict, docker_config)
    
    # Substitute environment variables
    config_dict = substitute_env_vars(config_dict)
    
    logger.info(f"Configuration loaded: {config_dict.get('service', {}).get('name', 'unknown')}")
    
    return Config(config_dict)


def validate_config(config: Config) -> bool:
    """
    Validate configuration has required fields.
    Raises ValueError if configuration is invalid.
    """
    required_fields = [
        'service.name',
        'service.host',
        'service.port',
    ]
    
    for field_path in required_fields:
        parts = field_path.split('.')
        obj = config
        
        for part in parts:
            if not hasattr(obj, part):
                raise ValueError(f"Missing required configuration: {field_path}")
            obj = getattr(obj, part)
    
    # Validate databases configuration
    if not hasattr(config, 'databases') or not config.databases._config:
        raise ValueError("No database configurations found")
    
    logger.info("Configuration validation passed")
    return True


# Singleton instance
_config = None


def get_config_instance() -> Config:
    """Get singleton config instance"""
    global _config
    if _config is None:
        _config = get_config()
    return _config
