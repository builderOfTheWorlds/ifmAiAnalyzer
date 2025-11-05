"""
Logging setup for IFM NLQ Service.
Provides consistent logging configuration across the service.
"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    log_format: Optional[str] = None,
    max_bytes: int = 10485760,  # 10MB
    backup_count: int = 5,
    module_levels: Optional[dict] = None
) -> logging.Logger:
    """
    Setup logging configuration for the service.
    
    Args:
        log_level: Default log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (optional)
        log_format: Log message format
        max_bytes: Maximum size of log file before rotation
        backup_count: Number of backup files to keep
        module_levels: Dict of module-specific log levels
    
    Returns:
        Configured root logger
    """
    # Default format
    if not log_format:
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Convert string level to logging constant
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(log_format)
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (if log_file specified)
    if log_file:
        # Create log directory if it doesn't exist
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Set module-specific log levels
    if module_levels:
        for module_name, level in module_levels.items():
            module_logger = logging.getLogger(module_name)
            module_numeric_level = getattr(logging, level.upper(), logging.INFO)
            module_logger.setLevel(module_numeric_level)
    
    # Suppress noisy third-party loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    
    return root_logger


def setup_logging_from_config(config) -> logging.Logger:
    """
    Setup logging from configuration object.
    
    Args:
        config: Configuration object with logging settings
    
    Returns:
        Configured root logger
    """
    log_config = config.logging
    
    return setup_logging(
        log_level=log_config.level,
        log_file=log_config.get('file'),
        log_format=log_config.get('format'),
        max_bytes=log_config.get('max_bytes', 10485760),
        backup_count=log_config.get('backup_count', 5),
        module_levels=log_config.get('modules', {})
    )


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger for a specific module.
    
    Args:
        name: Module name (typically __name__)
    
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


# Convenience functions for common log patterns
def log_service_start(logger: logging.Logger, service_name: str, version: str, host: str, port: int):
    """Log service startup information"""
    logger.info("=" * 70)
    logger.info(f"{service_name} v{version}")
    logger.info("=" * 70)
    logger.info(f"Starting service on {host}:{port}")


def log_service_stop(logger: logging.Logger, service_name: str):
    """Log service shutdown"""
    logger.info("=" * 70)
    logger.info(f"{service_name} shutting down")
    logger.info("=" * 70)


def log_request(logger: logging.Logger, method: str, path: str, status: int, duration_ms: float):
    """Log HTTP request"""
    logger.info(f"{method} {path} - {status} ({duration_ms:.2f}ms)")


def log_error(logger: logging.Logger, error: Exception, context: str = ""):
    """Log error with context"""
    if context:
        logger.error(f"{context}: {error}", exc_info=True)
    else:
        logger.error(f"Error: {error}", exc_info=True)


if __name__ == '__main__':
    # Test logging setup
    logger = setup_logging(
        log_level="DEBUG",
        log_file="test.log",
        module_levels={
            'test.module': 'WARNING'
        }
    )
    
    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")
    
    # Test module logger
    module_logger = get_logger('test.module')
    module_logger.debug("This should not appear")
    module_logger.warning("This should appear")
    
    print("Logging test complete - check test.log")
