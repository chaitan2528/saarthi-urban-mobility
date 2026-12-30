from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from fastapi import UploadFile


class ImageValidationError(Exception):
    """Raised when an uploaded image fails extension, size, or magic-byte checks."""

    def __init__(self, message: str, status_code: int = 415) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class StoredImageResult:
    storage_key: str
    storage_backend: str
    content_type: str
    file_size_bytes: int


class ImageStorageBackend(Protocol):
    """Abstraction allowing local disk storage to swap to cloud object storage later."""

    async def save_image(self, file: UploadFile) -> StoredImageResult: ...

    def delete_image(self, storage_key: str) -> None: ...


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

CONTENT_TYPE_BY_FORMAT = {
    "jpeg": ("image/jpeg", ".jpg"),
    "png": ("image/png", ".png"),
    "webp": ("image/webp", ".webp"),
}


def detect_image_format(data: bytes) -> str | None:
    """Inspect magic bytes directly rather than trusting user headers or filenames."""
    if len(data) < 12:
        return None
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


class LocalDiskStorageBackend:
    """Stores validated images under an isolated directory using server-generated UUIDs."""

    def __init__(self, base_dir: str | Path, max_size_bytes: int) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.max_size_bytes = max_size_bytes

    async def save_image(self, file: UploadFile) -> StoredImageResult:
        raw_name = file.filename or ""
        ext = Path(raw_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ImageValidationError(
                "Unsupported image extension. Allowed: .jpg, .jpeg, .png, .webp.",
                status_code=415,
            )

        # Read bounded chunks to enforce max size without exhausting memory
        chunks: list[bytes] = []
        total_bytes = 0
        chunk_size = 65536
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > self.max_size_bytes:
                raise ImageValidationError(
                    f"Image exceeds maximum allowed size of {self.max_size_bytes} bytes.",
                    status_code=413,
                )
            chunks.append(chunk)

        if total_bytes == 0:
            raise ImageValidationError("Uploaded image file is empty.", status_code=400)

        data = b"".join(chunks)
        detected = detect_image_format(data)
        if detected is None:
            raise ImageValidationError(
                "Uploaded file content does not match a valid JPEG, PNG, or WEBP image.",
                status_code=415,
            )

        canonical_mime, canonical_ext = CONTENT_TYPE_BY_FORMAT[detected]
        storage_key = f"{uuid4().hex}{canonical_ext}"

        self.base_dir.mkdir(parents=True, exist_ok=True)
        target_path = (self.base_dir / storage_key).resolve()

        # Defense-in-depth path traversal guard
        if target_path.parent != self.base_dir:
            raise ImageValidationError("Invalid storage destination.", status_code=400)

        target_path.write_bytes(data)

        return StoredImageResult(
            storage_key=storage_key,
            storage_backend="local",
            content_type=canonical_mime,
            file_size_bytes=total_bytes,
        )

    def delete_image(self, storage_key: str) -> None:
        safe_name = Path(storage_key).name
        target_path = (self.base_dir / safe_name).resolve()
        if target_path.parent == self.base_dir and target_path.exists():
            target_path.unlink(missing_ok=True)
