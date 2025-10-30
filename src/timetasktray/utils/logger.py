"""
Logging configuration for TimeTaskTray
"""
import logging
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler


def get_log_dir() -> Path:
    """Get XDG_STATE_HOME directory for logs"""
    xdg_state = os.environ.get('XDG_STATE_HOME')
    if xdg_state:
        base_dir = Path(xdg_state)
    else:
        base_dir = Path.home() / '.local' / 'state'
    
    log_dir = base_dir / 'timetasktray'
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def setup_logging(level=logging.INFO) -> logging.Logger:
    """Setup application logging"""
    log_dir = get_log_dir()
    log_file = log_dir / 'timetasktray.log'
    
    # Create logger
    logger = logging.getLogger('timetasktray')
    logger.setLevel(level)
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # File handler with rotation
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5
    )
    file_handler.setLevel(level)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Add handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger
