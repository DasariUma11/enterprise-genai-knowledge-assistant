"""Centralized logging configuration."""

import logging
import sys

from app.core.app_settings import settings

_configured = False


def get_logger(name: str) -> logging.Logger:
    global _configured
    if not _configured:
        logging.basicConfig(
            level=getattr(logging, settings.log_level.upper(), logging.INFO),
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(settings.log_dir / "app.log"),
            ],
        )
        _configured = True
    return logging.getLogger(name)
