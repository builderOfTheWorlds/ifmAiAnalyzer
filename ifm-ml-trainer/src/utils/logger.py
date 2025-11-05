"""
Logging configuration for IFM ML Trainer.
Sets up structured logging with file rotation.
"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional


def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    log_format: Optional[str] = None,
    max_bytes: int = 10485760,  # 10MB
    backup_count: int = 5,
    console: bool = True
) -> logging.Logger:
    """
    Setup logging configuration.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (None = no file logging)
        log_format: Custom log format string
        max_bytes: Maximum log file size before rotation
        backup_count: Number of backup log files to keep
        console: Whether to log to console
    
    Returns:
        Root logger
    """
    # Default format
    if log_format is None:
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(log_format)
    
    # Console handler
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, level.upper()))
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    # File handler with rotation
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        file_handler.setLevel(getattr(logging, level.upper()))
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger with the specified name.
    
    Args:
        name: Logger name (typically __name__)
    
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


# Convenience functions for common log levels
def debug(message: str, logger_name: str = "ifm-ml-trainer"):
    """Log debug message"""
    logging.getLogger(logger_name).debug(message)


def info(message: str, logger_name: str = "ifm-ml-trainer"):
    """Log info message"""
    logging.getLogger(logger_name).info(message)


def warning(message: str, logger_name: str = "ifm-ml-trainer"):
    """Log warning message"""
    logging.getLogger(logger_name).warning(message)


def error(message: str, logger_name: str = "ifm-ml-trainer", exc_info: bool = False):
    """Log error message"""
    logging.getLogger(logger_name).error(message, exc_info=exc_info)


def critical(message: str, logger_name: str = "ifm-ml-trainer"):
    """Log critical message"""
    logging.getLogger(logger_name).critical(message)
