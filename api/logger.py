"""
Centralized logging framework for ShopSense API and analytical services.
Automatically creates logs/ directory and writes structured entries to logs/system.log.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from backend.config import LOGS_DIR, SYSTEM_LOG_PATH


def get_system_logger(name: str = "shopsense") -> logging.Logger:
    """
    Returns a configured logger writing to logs/system.log and console stream.
    Creates logs/ folder automatically if missing.
    """
    Path(LOGS_DIR).mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        SYSTEM_LOG_PATH,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

    return logger


system_logger = get_system_logger("shopsense.system")

