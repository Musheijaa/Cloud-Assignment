"""Centralized logging configuration and custom exception handlers."""

import logging
import sys
from pathlib import Path


class PipelineException(Exception):
    """Base exception for patent pipeline errors."""
    pass


class DataLoadError(PipelineException):
    """Raised when data loading fails."""
    pass


class DataCleaningError(PipelineException):
    """Raised when data cleaning fails."""
    pass


class DatabaseError(PipelineException):
    """Raised when database operations fail."""
    pass


class QueryError(PipelineException):
    """Raised when query execution fails."""
    pass


def setup_logging(log_file: str = "patent_pipeline.log", level: int = logging.INFO) -> None:
    """Configure logging to write to both file and console."""
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File handler
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers = []  # Clear any existing handlers
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
