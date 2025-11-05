"""
Configuration loader for IFM ML Trainer.
Loads and validates YAML configuration with environment variable substitution.
"""
import os
import re
from pathlib import Path
from typing import Any, Dict
import yaml
from dataclasses import dataclass


@dataclass
class ServerConfig:
    """Server configuration"""
    host: str
    port: int
    workers: int
    reload: bool


@dataclass
class TrainingConfig:
    """Training configuration"""
    data_path: str
    model_output: str
    auto_train: Dict[str, Any]
    validation: Dict[str, Any]
    test_split: float
    validation_split: float


@dataclass
class ModelConfig:
    """Model configuration"""
    type: str
    xgboost: Dict[str, Any]
    random_forest: Dict[str, Any]
    versioning: Dict[str, Any]


@dataclass
class FeaturesConfig:
    """Features configuration"""
    include: list
    normalize: bool
    normalization_method: str


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str
    format: str
    file: str
    max_bytes: int
    backup_count: int
    console: bool


@dataclass
class ServicesConfig:
    """External services configuration"""
    proxy: Dict[str, Any]
    db_discovery: Dict[str, Any]


@dataclass
class MonitoringConfig:
    """Monitoring configuration"""
    enable_metrics: bool
    metrics_interval_seconds: int
    track_training_history: bool


class Config:
    """Main configuration class"""
    
    def __init__(self, config_dict: Dict[str, Any]):
        """Initialize configuration from dictionary"""
        self.server = ServerConfig(**config_dict.get('server', {}))
        self.training = TrainingConfig(**config_dict.get('training', {}))
        self.model = ModelConfig(**config_dict.get('model', {}))
        self.features = FeaturesConfig(**config_dict.get('features', {}))
        self.logging = LoggingConfig(**config_dict.get('logging', {}))
        self.services = ServicesConfig(**config_dict.get('services', {}))
        self.monitoring = MonitoringConfig(**config_dict.get('monitoring', {}))
        
        # Raw config for backward compatibility
        self._raw = config_dict
    
    def get(self, key: str, default=None):
        """Get configuration value by key path (e.g., 'server.port')"""
        keys = key.split('.')
        value = self._raw
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            
            if value is None:
                return default
        
        return value


def load_config(config_path: str = None) -> Config:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to config file. If None, auto-detect based on environment.
    
    Returns:
        Config object
    """
    if config_path is None:
        # Auto-detect config file
        config_dir = Path(__file__).parent.parent.parent / "config"
        
        # Check if running in Docker
        if os.path.exists("/.dockerenv") or os.environ.get("DOCKER_CONTAINER"):
            config_path = config_dir / "config.docker.yaml"
        else:
            config_path = config_dir / "config.yaml"
    else:
        config_path = Path(config_path)
    
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    # Load YAML
    with open(config_path, 'r') as f:
        config_text = f.read()
    
    # Substitute environment variables
    config_text = substitute_env_vars(config_text)
    
    # Parse YAML
    config_dict = yaml.safe_load(config_text)
    
    # Create Config object
    config = Config(config_dict)
    
    return config


def substitute_env_vars(text: str) -> str:
    """
    Substitute environment variables in text.
    Supports ${VAR_NAME} and ${VAR_NAME:-default_value} syntax.
    
    Args:
        text: Text containing environment variable placeholders
    
    Returns:
        Text with variables substituted
    """
    # Pattern: ${VAR_NAME} or ${VAR_NAME:-default}
    pattern = r'\$\{([^}:]+)(?::(-)?([^}]*))?\}'
    
    def replace(match):
        var_name = match.group(1)
        has_default = match.group(2) is not None
        default_value = match.group(3) if has_default else None
        
        # Get environment variable
        value = os.environ.get(var_name)
        
        if value is None:
            if has_default:
                return default_value
            else:
                # Keep placeholder if no default
                return match.group(0)
        
        return value
    
    return re.sub(pattern, replace, text)


def get_config() -> Config:
    """
    Get the global configuration instance.
    Loads config on first call.
    """
    global _config_instance
    
    if _config_instance is None:
        _config_instance = load_config()
    
    return _config_instance


# Global config instance
_config_instance = None
