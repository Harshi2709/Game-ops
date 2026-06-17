import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
import os

# Create logs directory if it doesn't exist
LOGS_DIR = Path(__file__).parent.parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# Log file path
LOG_FILE = LOGS_DIR / "game_ops.log"


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    
    # Get log level from environment or use default
    level = os.getenv("LOG_LEVEL", log_level).upper()
    log_level_value = getattr(logging, level, logging.INFO)
    
    # Create logger
    logger = logging.getLogger("game_ops")
    logger.setLevel(log_level_value)
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Format for log messages
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    formatter = logging.Formatter(log_format, date_format)
    
    # File handler - rotating (10MB max, keep 5 old files)
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setLevel(log_level_value)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level_value)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    logger.info(f"Logging configured - Level: {level}, File: {LOG_FILE}")
    
    return logger


def get_logger(name: str = "game_ops") -> logging.Logger:
    """Get logger instance"""
    return logging.getLogger(name)


# Initialize default logger
logger = setup_logging()
