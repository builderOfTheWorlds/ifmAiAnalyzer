"""
Logging setup for IFM DB Discovery service.
"""
import logging
import logging.handlers
from pathlib import Path
from typing import Optional
import sys


def setup_logging_from_config(config) -> None:
    """
    Setup logging based on configuration.
    
    Args:
        config: Configuration object
    """
    # Get log level
    log_level = getattr(logging, config.logging.level.upper(), logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(config.logging.format)
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (rotating)
    log_file = Path(config.logging.file)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=config.logging.max_bytes,
        backupCount=config.logging.backup_count
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # Set module-specific log levels
    if hasattr(config.logging, 'modules'):
        for module_name, module_level in config.logging.modules._config.items():
            module_logger = logging.getLogger(module_name)
            module_logger.setLevel(getattr(logging, module_level.upper(), logging.INFO))
    
    logging.info(f"Logging initialized (level: {config.logging.level}, file: {log_file})")


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logging.getLogger(name)


def log_service_start(logger: logging.Logger, service_name: str, version: str, host: str, port: int) -> None:
    """Log service startup information"""
    logger.info("=" * 60)
    logger.info(f"Starting {service_name} v{version}")
    logger.info(f"Listening on {host}:{port}")
    logger.info("=" * 60)


def log_service_stop(logger: logging.Logger, service_name: str) -> None:
    """Log service shutdown"""
    logger.info("=" * 60)
    logger.info(f"Stopping {service_name}")
    logger.info("=" * 60)


def log_discovery_start(logger: logging.Logger, databases: list) -> None:
    """Log discovery process start"""
    logger.info("-" * 60)
    logger.info(f"Starting schema discovery for {len(databases)} database(s)")
    for db in databases:
        logger.info(f"  - {db}")
    logger.info("-" * 60)


def log_discovery_complete(logger: logging.Logger, result: dict) -> None:
    """Log discovery completion"""
    logger.info("-" * 60)
    logger.info("Schema discovery complete")
    logger.info(f"  Databases: {result.get('database_count', 0)}")
    logger.info(f"  Tables: {result.get('table_count', 0)}")
    logger.info(f"  Columns: {result.get('column_count', 0)}")
    logger.info("-" * 60)
