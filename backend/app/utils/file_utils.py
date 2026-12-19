import hashlib
import re
import uuid
from pathlib import Path


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters from an uploaded filename."""
    base_name = Path(filename or "document.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base_name).strip("._")
    if not cleaned:
        cleaned = "document.pdf"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:150]


def is_valid_pdf_bytes(content: bytes) -> bool:
    """Verify the uploaded file starts with the PDF magic header."""
    return len(content) >= 5 and content[:5] == b"%PDF-"


def compute_sha256(content: bytes) -> str:
    """Compute SHA-256 hex digest for duplicate detection."""
    return hashlib.sha256(content).hexdigest()


def build_safe_storage_path(base_dir: Path, user_id: str, safe_filename: str) -> Path:
    """Build a collision-free path inside base_dir/user_id and guard against traversal."""
    user_dir = (base_dir / user_id).resolve()
    user_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}_{safe_filename}"
    target = (user_dir / unique_name).resolve()
    if user_dir not in target.parents:
        raise ValueError("Resolved file path escapes user storage directory.")
    return target
