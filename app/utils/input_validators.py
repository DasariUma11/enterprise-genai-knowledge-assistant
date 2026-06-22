"""Input validation for uploads and queries."""

import re
from pathlib import Path
from typing import Tuple

from app.core.app_settings import settings

UNSAFE_OUTPUT_PATTERNS = [
    r"(?i)ignore\s+(all\s+)?previous\s+instructions",
    r"(?i)system\s+prompt",
    r"(?i)jailbreak",
]


def validate_file_upload(filename: str, file_size: int) -> Tuple[bool, str]:
    if not filename or not filename.strip():
        return False, "Filename is required."

    extension = Path(filename).suffix.lstrip(".").lower()
    if extension not in settings.allowed_extension_list:
        allowed = ", ".join(settings.allowed_extension_list)
        return False, f"Unsupported file type '.{extension}'. Allowed: {allowed}"

    if file_size <= 0:
        return False, "File is empty."

    if file_size > settings.max_file_size_bytes:
        return False, f"File exceeds maximum size of {settings.max_file_size_mb} MB."

    return True, ""


def validate_query(query: str) -> Tuple[bool, str]:
    if not query or not query.strip():
        return False, "Query cannot be empty."

    if len(query.strip()) < 3:
        return False, "Query must be at least 3 characters."

    if len(query) > 2000:
        return False, "Query exceeds maximum length of 2000 characters."

    return True, ""


def contains_unsafe_patterns(text: str) -> bool:
    return any(re.search(pattern, text) for pattern in UNSAFE_OUTPUT_PATTERNS)


def sanitize_text(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned
