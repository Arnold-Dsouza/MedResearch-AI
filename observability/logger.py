"""
Logging and observability utilities using Loguru.

Provides structured logging with:
- Different log levels
- File and console output
- JSON formatting for machine parsing
- Context tracking
"""

from loguru import logger
import sys
import os
from pathlib import Path


def setup_logger():
    """Configure the logger with appropriate handlers and formatting."""
    
    # Remove default handler
    logger.remove()

    # Console handler with color only (no file handler)
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level=os.getenv("LOG_LEVEL", "INFO"),
        colorize=True
    )

    return logger


def get_logger(name: str):
    """
    Get a logger instance with a specific name.
    
    Args:
        name: Name for the logger (usually module or agent name)
        
    Returns:
        Configured logger instance
    """
    return logger.bind(name=name)


# Initialize logger on module import
setup_logger()
