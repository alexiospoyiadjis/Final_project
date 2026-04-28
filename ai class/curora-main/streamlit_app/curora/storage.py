"""Local file storage for place images.

Equivalent to StorageService.swift on Firebase Storage.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PIL import Image

from .db import IMAGES_DIR


def save_place_image(file_obj, user_id: str, place_id: str) -> str:
    """Compress and save an uploaded image. Returns the relative path string."""
    if file_obj is None:
        return ""
    user_dir = IMAGES_DIR / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    path = user_dir / f"{place_id}.jpg"

    img = Image.open(file_obj)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((1600, 1600))
    img.save(path, "JPEG", quality=82, optimize=True)
    return str(path)


def delete_place_image(image_path: str) -> None:
    if not image_path:
        return
    p = Path(image_path)
    if p.exists():
        p.unlink()


def load_image(image_path: str) -> Optional[Image.Image]:
    if not image_path:
        return None
    p = Path(image_path)
    if not p.exists():
        return None
    return Image.open(p)
