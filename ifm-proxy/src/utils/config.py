"""
Configuration management for IFM Proxy Service.
Loads configuration from YAML files with environment variable substitution.
"""
import os
import re
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
import yaml

logger = logging.getLogger(__name__)


@dataclass
class ServiceConfig:
    """Service-level configuration"""
    name: str = "ifm-proxy"
    version: str = "1.0.0"
    description: str = ""
    host: str = "0.0.0.0"
    port: int = 5687
    workers: int = 4
    log_level: str = "INFO"
    log_file: str = "logs/proxy.log"
    log_rotation: str = "daily"
    log_retention_days: int = 30


@dataclass
class ProxyConfig:
    """Proxy behavior configuration"""
    max_queue_size: int = 10000
    batch_size: int = 100
    batch_timeout_seconds: float = 1.0
    max_connections: int = 500
    max_connections_per_host: int = 100
    request_timeout: int = 30
    verify_ssl: bool = False
    capture_enabled: bool = True
    save_interval_seconds: int = 60
    max_captured_transactions: int = 50000


@dataclass
class TargetConfig:
    """Target application configuration"""
    endpoint: str = "http://localhost:2345/ifmAnalyzerTestApp/receive/json"
    timeout: int = 30
    connect_timeout: int = 5
    retry_enabled: bool = True
    retry_count: int = 3
    retry_delay: int = 1


@dataclass
class DatabaseConnection:
    """Single database connection configuration"""
    name: str
    host: str
    port: int
    username: str
    password: str
    database: str
    type: str = "postgresql"
    ssl_enabled: bool = False
    pool_size: int = 10
    max_overflow: int = 20

    def get_connection_string(self) -> str:
        """Generate SQLAlchemy connection string"""
        db_type_map = {
            'postgresql': 'postgresql+psycopg2',
            'mysql': 'mysql+pymysql',
            'oracle': 'oracle+cx_oracle',
            'sqlserver': 'mssql+pyodbc'
        }
        
        driver = db_type_map.get(self.type, 'postgresql+psycopg2')
        conn_str = f"{driver}://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
        
        if self.ssl_enabled:
            conn_str += "?sslmode=require"
        
        return conn_str


@dataclass
class DatabaseConfig:
    """Database monitoring configuration"""
    monitor_enabled: bool = True
    monitor_interval_seconds: float = 2.0
    transaction_match_window_seconds: int = 60
    connections: List[DatabaseConnection] = field(default_factory=list)


@dataclass
class StorageConfig:
    """Storage configuration"""
    data_dir: str = "data/captured"
    format: str = "json"
    filename_pattern: str = "transactions_{timestamp}.json"
    max_file_size_mb: int = 100


@dataclass
class HealthCheckConfig:
    """Health check configuration"""
    enabled: bool = True
    interval_seconds: int = 30
    timeout_seconds: int = 5
    check_target: bool = True
    check_database: bool = True


@dataclass
class MonitoringConfig:
    """Monitoring configuration"""
    enabled: bool = True
    stats_enabled: bool = True
    stats_window_seconds: int = 60
    track_latency: bool = True
    track_throughput: bool = True
    track_errors: bool = True


@dataclass
class SecurityConfig:
    """Security configuration"""
    api_key: Optional[str] = None
    api_key_header: str = "X-API-Key"
    rate_limit_enabled: bool = False
    rate_limit_per_minute: int = 1000


@dataclass
class DevelopmentConfig:
    """Development settings"""
    debug: bool = False
    reload: bool = False
    mock_mode: bool = False


class Config:
    """Master configuration class"""
    
    def __init__(
        self,
        service: ServiceConfig,
        proxy: ProxyConfig,
        target: TargetConfig,
        database: DatabaseConfig,
        storage: StorageConfig,
        healthcheck: HealthCheckConfig,
        monitoring: MonitoringConfig,
        security: SecurityConfig,
        development: DevelopmentConfig
    ):
        self.service = service
        self.proxy = proxy
        self.target = target
        self.database = database
        self.storage = storage
        self.healthcheck = healthcheck
        self.monitoring = monitoring
        self.security = security
        self.development = development
        
        # Resolve paths
        self._resolve_paths()
        
        # Create directories
        self._create_directories()
    
    def _resolve_paths(self):
        """Resolve relative paths"""
        # Make storage path absolute
        if not os.path.isabs(self.storage.data_dir):
            self.storage.data_dir = os.path.abspath(self.storage.data_dir)
        
        # Make log file path absolute
        if not os.path.isabs(self.service.log_file):
            self.service.log_file = os.path.abspath(self.service.log_file)
    
    def _create_directories(self):
        """Create necessary directories"""
        directories = [
            self.storage.data_dir,
            os.path.dirname(self.service.log_file)
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
            logger.debug(f"Ensured directory exists: {directory}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            'service': self.service.__dict__,
            'proxy': self.proxy.__dict__,
            'target': self.target.__dict__,
            'database': {
                'monitor_enabled': self.database.monitor_enabled,
                'monitor_interval_seconds': self.database.monitor_interval_seconds,
                'transaction_match_window_seconds': self.database.transaction_match_window_seconds,
                'connections': [
                    {k: '***' if k == 'password' else v for k, v in conn.__dict__.items()}
                    for conn in self.database.connections
                ]
            },
            'storage': self.storage.__dict__,
            'healthcheck': self.healthcheck.__dict__,
            'monitoring': self.monitoring.__dict__,
            'security': {
                **self.security.__dict__,
                'api_key': '***' if self.security.api_key else None
            },
            'development': self.development.__dict__
        }
    
    @classmethod
    def from_yaml(cls, config_path: Optional[Path] = None) -> 'Config':
        """Load configuration from YAML file"""
        if config_path is None:
            # Try to auto-detect config file
            if os.getenv('DOCKER_CONTAINER'):
                config_path = Path('config/config.docker.yaml')
            else:
                config_path = Path('config/config.yaml')
        
        if not config_path.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {config_path}\n"
                f"Please ensure the config file exists."
            )
        
        logger.info(f"Loading configuration from: {config_path}")
        
        # Read YAML file
        with open(config_path, 'r') as f:
            raw_config = yaml.safe_load(f)
        
        # Substitute environment variables
        config_dict = cls._substitute_env_vars(raw_config)
        
        # Parse configuration sections
        service_cfg = ServiceConfig(**config_dict.get('service', {}))
        proxy_cfg = ProxyConfig(**config_dict.get('proxy', {}))
        target_cfg = TargetConfig(**config_dict.get('target', {}))
        storage_cfg = StorageConfig(**config_dict.get('storage', {}))
        healthcheck_cfg = HealthCheckConfig(**config_dict.get('healthcheck', {}))
        monitoring_cfg = MonitoringConfig(**config_dict.get('monitoring', {}))
        security_cfg = SecurityConfig(**config_dict.get('security', {}))
        development_cfg = DevelopmentConfig(**config_dict.get('development', {}))
        
        # Parse database configuration
        db_dict = config_dict.get('database', {})
        db_connections = []
        
        for conn_dict in db_dict.get('connections', []):
            db_conn = DatabaseConnection(**conn_dict)
            db_connections.append(db_conn)
        
        database_cfg = DatabaseConfig(
            monitor_enabled=db_dict.get('monitor_enabled', True),
            monitor_interval_seconds=db_dict.get('monitor_interval_seconds', 2.0),
            transaction_match_window_seconds=db_dict.get('transaction_match_window_seconds', 60),
            connections=db_connections
        )
        
        logger.info(f"Configuration loaded successfully")
        logger.info(f"Service: {service_cfg.name} v{service_cfg.version}")
        logger.info(f"Port: {service_cfg.port}")
        logger.info(f"Target: {target_cfg.endpoint}")
        logger.info(f"Database monitoring: {database_cfg.monitor_enabled}")
        logger.info(f"Databases configured: {len(database_cfg.connections)}")
        
        return cls(
            service=service_cfg,
            proxy=proxy_cfg,
            target=target_cfg,
            database=database_cfg,
            storage=storage_cfg,
            healthcheck=healthcheck_cfg,
            monitoring=monitoring_cfg,
            security=security_cfg,
            development=development_cfg
        )
    
    @staticmethod
    def _substitute_env_vars(config_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Recursively substitute environment variables in config.
        Supports ${VAR_NAME} and ${VAR_NAME:default_value} syntax.
        """
        if isinstance(config_dict, dict):
            return {
                key: Config._substitute_env_vars(value)
                for key, value in config_dict.items()
            }
        elif isinstance(config_dict, list):
            return [Config._substitute_env_vars(item) for item in config_dict]
        elif isinstance(config_dict, str):
            # Pattern: ${VAR_NAME} or ${VAR_NAME:default}
            pattern = r'\$\{([^}:]+)(?::([^}]*))?\}'
            
            def replace_env_var(match):
                var_name = match.group(1)
                default_value = match.group(2) if match.group(2) is not None else ''
                return os.getenv(var_name, default_value)
            
            return re.sub(pattern, replace_env_var, config_dict)
        else:
            return config_dict


# Singleton instance
_config_instance: Optional[Config] = None


def get_config(config_path: Optional[Path] = None) -> Config:
    """Get the global configuration instance"""
    global _config_instance
    if _config_instance is None:
        _config_instance = Config.from_yaml(config_path)
    return _config_instance


def reset_config():
    """Reset the configuration instance (mainly for testing)"""
    global _config_instance
    _config_instance = None
    logger.debug("Configuration instance reset")
