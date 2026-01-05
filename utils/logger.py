"""
Logger module for application-wide logging.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

# Global logger cache
_loggers = {}
_initialized = False
_log_file = None


def setup_logger(
    log_dir: Optional[str] = None,
    log_level: int = logging.INFO,
    console_output: bool = True
) -> logging.Logger:
    """
    Set up the root logger for the application.
    
    Args:
        log_dir: Directory for log files (default: ~/SaveManager/logs)
        log_level: Logging level
        console_output: Whether to output to console
        
    Returns:
        Configured root logger
    """
    global _initialized, _log_file
    
    if _initialized:
        return logging.getLogger('SaveManager')
    
    # Set up log directory
    if log_dir is None:
        log_dir = os.path.join(os.path.expanduser('~'), 'SaveManager', 'logs')
    
    os.makedirs(log_dir, exist_ok=True)
    
    # Create log filename with date
    log_filename = f"savemanager_{datetime.now().strftime('%Y%m%d')}.log"
    _log_file = os.path.join(log_dir, log_filename)
    
    # Configure root logger
    root_logger = logging.getLogger('SaveManager')
    root_logger.setLevel(log_level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # File handler
    file_handler = logging.FileHandler(_log_file, encoding='utf-8')
    file_handler.setLevel(log_level)
    file_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_format)
    root_logger.addHandler(file_handler)
    
    # Console handler
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_format = logging.Formatter(
            '%(levelname)-8s | %(message)s'
        )
        console_handler.setFormatter(console_format)
        root_logger.addHandler(console_handler)
    
    _initialized = True
    root_logger.info(f"Logger initialized. Log file: {_log_file}")
    
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a module.
    
    Args:
        name: Module name (typically __name__)
        
    Returns:
        Logger instance
    """
    global _loggers
    
    if name in _loggers:
        return _loggers[name]
    
    # Ensure root logger is set up
    if not _initialized:
        setup_logger()
    
    # Create child logger
    if name.startswith('__'):
        logger_name = f"SaveManager.{name.split('.')[-1]}"
    else:
        logger_name = f"SaveManager.{name}"
    
    logger = logging.getLogger(logger_name)
    _loggers[name] = logger
    
    return logger


def get_log_file() -> Optional[str]:
    """Get the current log file path."""
    return _log_file


def cleanup_old_logs(log_dir: Optional[str] = None, keep_days: int = 30) -> int:
    """
    Remove log files older than specified days.
    
    Args:
        log_dir: Directory containing logs
        keep_days: Number of days to keep logs
        
    Returns:
        Number of files deleted
    """
    if log_dir is None:
        log_dir = os.path.join(os.path.expanduser('~'), 'SaveManager', 'logs')
    
    if not os.path.exists(log_dir):
        return 0
    
    deleted = 0
    cutoff = datetime.now().timestamp() - (keep_days * 24 * 60 * 60)
    
    for filename in os.listdir(log_dir):
        if filename.endswith('.log'):
            filepath = os.path.join(log_dir, filename)
            if os.path.getmtime(filepath) < cutoff:
                try:
                    os.remove(filepath)
                    deleted += 1
                except Exception:
                    pass
    
    return deleted
