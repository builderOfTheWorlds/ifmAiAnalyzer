"""
Configuration loader for IFM NLQ Service.
Loads and validates YAML configuration files.
"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ConfigDict(dict):
    """
    Dictionary that allows attribute-style access.
    Example: config.service.port instead of config['service']['port']
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for key, value in self.items():
            if isinstance(value, dict):
                self[key] = ConfigDict(value)
    
    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(f"Config has no attribute '{key}'")
    
    def __setattr__(self, key, value):
        self[key] = value
    
    def get(self, key, default=None):
        """Get with default value"""
        try:
            return self[key]
        except KeyError:
            return default


def substitute_env_vars(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively substitute environment variables in config.
    Supports ${VAR_NAME} and ${VAR_NAME:-default} syntax.
    """
    import re
    
    def substitute_value(value):
        if isinstance(value, str):
            # Pattern: ${VAR_NAME} or ${VAR_NAME:-default}
            pattern = r'\$\{([^}:]+)(?::-(.[^}]*))?\}'
            
            def replace_match(match):
                var_name = match.group(1)
                default_value = match.group(2) if match.group(2) is not None else ''
                return os.getenv(var_name, default_value)
            
            return re.sub(pattern, replace_match, value)
        
        elif isinstance(value, dict):
            return {k: substitute_value(v) for k, v in value.items()}
        
        elif isinstance(value, list):
            return [substitute_value(item) for item in value]
        
        return value
    
    return substitute_value(config)


def load_config(config_path: Optional[str] = None) -> ConfigDict:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to config file. If None, looks for config in standard locations.
    
    Returns:
        ConfigDict object with configuration
    """
    # Determine config file path
    if config_path:
        config_file = Path(config_path)
    else:
        # Check for Docker environment
        if os.getenv('DOCKER_ENV') == '1':
            config_file = Path('/app/config/config.docker.yaml')
        else:
            # Look in standard locations
            possible_paths = [
                Path('config/config.yaml'),
                Path('config.yaml'),
                Path('../config/config.yaml'),
            ]
            
            config_file = None
            for path in possible_paths:
                if path.exists():
                    config_file = path
                    break
            
            if not config_file:
                raise FileNotFoundError(
                    f"Config file not found. Looked in: {[str(p) for p in possible_paths]}"
                )
    
    if not config_file.exists():
        raise FileNotFoundError(f"Config file not found: {config_file}")
    
    logger.info(f"Loading configuration from: {config_file}")
    
    # Load YAML
    with open(config_file, 'r') as f:
        config_data = yaml.safe_load(f)
    
    # Substitute environment variables
    config_data = substitute_env_vars(config_data)
    
    # Convert to ConfigDict for attribute access
    config = ConfigDict(config_data)
    
    # Load baseline transaction template
    try:
        baseline_path = config_file.parent / 'baseline.json'
        if baseline_path.exists():
            logger.info(f"Loading baseline transaction template from: {baseline_path}")
            with open(baseline_path, 'r') as f:
                import json
                config.nlq.baseline_template = json.load(f)
        else:
            logger.warning(f"Baseline template not found at {baseline_path}")
            config.nlq.baseline_template = None
    except Exception as e:
        logger.error(f"Error loading baseline transaction template: {e}")
        config.nlq.baseline_template = None
        
    logger.info("Configuration loaded successfully")
    return config


def get_config(config_path: Optional[str] = None) -> ConfigDict:
    """
    Get configuration (convenience function).
    
    Args:
        config_path: Optional path to config file
    
    Returns:
        ConfigDict object
    """
    return load_config(config_path)


# Validation helpers
def validate_config(config: ConfigDict) -> bool:
    """
    Validate required configuration fields.
    
    Returns:
        True if valid, raises ValueError if invalid
    """
    required_fields = [
        ('service', 'host'),
        ('service', 'port'),
        ('nlq', 'models_path'),
        ('logging', 'level'),
    ]
    
    for *path, field in required_fields:
        current = config
        try:
            for part in path:
                current = current[part]
            if field not in current:
                raise ValueError(f"Missing required config: {'.'.join(path + [field])}")
        except (KeyError, TypeError):
            raise ValueError(f"Missing required config section: {'.'.join(path)}")
    
    return True


if __name__ == '__main__':
    # Test configuration loading
    import sys
    logging.basicConfig(level=logging.INFO)
    
    try:
        config = get_config()
        validate_config(config)
        
        print("Configuration loaded successfully!")
        print(f"Service: {config.service.name} v{config.service.version}")
        print(f"Host: {config.service.host}:{config.service.port}")
        print(f"Models path: {config.nlq.models_path}")
        print(f"Classification mode: {config.nlq.classification_mode}")
        print(f"Response mode: {config.nlq.response_mode}")
        print(f"Ollama enabled: {config.nlq.ollama.enabled}")
        
    except Exception as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
