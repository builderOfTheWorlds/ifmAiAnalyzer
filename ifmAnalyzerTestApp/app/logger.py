"""
Verbose debug logging configuration
"""
import logging
import logging.handlers
import os
import yaml
from pathlib import Path


def setup_logger(name: str) -> logging.Logger:
    """
    Set up a logger with verbose debug output to both console and rotating file.

    Args:
        name: Logger name (typically __name__ of the module)

    Returns:
        Configured logger instance
    """
    # Load config
    config_path = Path(__file__).parent.parent / "config" / "config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    log_config = config['logging']

    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_config['level']))
    logger.propagate = False

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Create formatter
    formatter = logging.Formatter(
        fmt=log_config['format'],
        datefmt=log_config['date_format']
    )

    # Console handler
    if log_config['console']['enabled']:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # File handler with rotation
    if log_config['file']['enabled']:
        log_dir = Path(log_config['file']['path']).parent
        log_dir.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            log_config['file']['path'],
            maxBytes=log_config['file']['max_bytes'],
            backupCount=log_config['file']['backup_count']
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    logger.debug(f"Logger '{name}' initialized with level {log_config['level']}")

    return logger
