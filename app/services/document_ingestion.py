"""Document ingestion: parse, validate, clean, and extract text from PDF, TXT, CSV, and Excel."""

from hashlib import md5
from io import BytesIO, StringIO
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd
from pypdf import PdfReader

from app.core.app_settings import settings
from app.utils.app_logging import get_logger
from app.utils.input_validators import sanitize_text

logger = get_logger(__name__)


def compute_file_hash(content: bytes) -> str:
    return md5(content).hexdigest()


def _clean_text(text: str) -> str:
    """Remove junk whitespace and normalize content."""
    if not text:
        return ""
    cleaned = sanitize_text(text)
    # Remove common PDF artifacts
    cleaned = cleaned.replace("\x00", "")
    return cleaned


def _parse_pdf(content: bytes) -> str:
    reader = PdfReader(BytesIO(content))
    pages = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages.append(page_text)
    return "\n\n".join(pages)


def _parse_txt(content: bytes) -> str:
    for encoding in ("utf-8", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Unable to decode text file.")


def _parse_csv(content: bytes) -> str:
    for encoding in ("utf-8", "latin-1"):
        try:
            df = pd.read_csv(StringIO(content.decode(encoding)))
            return df.to_string(index=False)
        except (UnicodeDecodeError, pd.errors.ParserError):
            continue
    raise ValueError("Unable to parse CSV file.")


def _parse_excel(content: bytes) -> str:
    df = pd.read_excel(BytesIO(content))
    return df.to_string(index=False)


_PARSER_FUNCTIONS = {
    "pdf": _parse_pdf,
    "txt": _parse_txt,
    "csv": _parse_csv,
    "xlsx": _parse_excel,
    "xls": _parse_excel,
}


def validate_document_content(text: str) -> Tuple[bool, str]:
    if not text or not text.strip():
        return False, "Document contains no extractable text."
    if len(text.strip()) < 10:
        return False, "Document content is too short to be useful."
    return True, ""


def ingest_document(filename: str, content: bytes) -> Dict:
    """
    Parse a document and return structured metadata + cleaned text.

    Returns dict with keys: filename, extension, version_hash, text, char_count
    """
    extension = Path(filename).suffix.lstrip(".").lower()
    allowed = set(settings.allowed_extension_list)
    if extension not in allowed:
        allowed_str = ", ".join(settings.allowed_extension_list)
        raise ValueError(f"Unsupported file extension: .{extension}. Allowed: {allowed_str}")

    parser = _PARSER_FUNCTIONS.get(extension)
    if parser is None:
        raise ValueError(f"No parser available for extension: .{extension}")

    version_hash = compute_file_hash(content)
    logger.info("Ingesting %s (hash=%s)", filename, version_hash)

    raw_text = parser(content)
    cleaned_text = _clean_text(raw_text)

    is_valid, error = validate_document_content(cleaned_text)
    if not is_valid:
        raise ValueError(error)

    return {
        "filename": filename,
        "extension": extension,
        "version_hash": version_hash,
        "text": cleaned_text,
        "char_count": len(cleaned_text),
    }


def ingest_documents(files: List[Tuple[str, bytes]]) -> Tuple[List[Dict], List[Dict]]:
    results = []
    errors = []
    for filename, content in files:
        try:
            results.append(ingest_document(filename, content))
        except Exception as exc:
            logger.error("Failed to ingest %s: %s", filename, exc)
            errors.append({"filename": filename, "error": str(exc)})
    return results, errors
