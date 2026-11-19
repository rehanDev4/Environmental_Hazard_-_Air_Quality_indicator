from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

ALLOWED = {".jpg", ".jpeg", ".png", ".webp"}


async def save_upload(file: UploadFile, upload_dir: str, max_mb: int) -> str:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(status_code=400, detail="Unsupported image type")
    content = await file.read()
    if len(content) > max_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large")
    folder = Path(upload_dir)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{suffix}"
    path = folder / name
    path.write_bytes(content)
    return str(path.as_posix())
