from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path
from typing import Any

import imagehash
import requests
from PIL import Image, ImageOps, ImageStat, UnidentifiedImageError

from config import MIN_CONTRAST, MIN_HEIGHT, MIN_WIDTH, OUTPUT_SIZE, REQUEST_TIMEOUT


class ImageValidationError(Exception):
    pass


def download_bytes(session: requests.Session, url: str) -> bytes:
    response = session.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "").lower()
    if "image" not in content_type and not url.lower().endswith(
        (".jpg", ".jpeg", ".png", ".webp")
    ):
        raise ImageValidationError(f"contenido no es imagen: {content_type}")
    return response.content


def validate_and_process_image(content: bytes, output_path: Path) -> dict[str, Any]:
    try:
        with Image.open(BytesIO(content)) as raw:
            raw = ImageOps.exif_transpose(raw)
            original_width, original_height = raw.size
            original_format = raw.format or "unknown"
            if original_width < MIN_WIDTH or original_height < MIN_HEIGHT:
                raise ImageValidationError("baja calidad")

            rgb = raw.convert("RGB")
            grayscale = rgb.convert("L")
            contrast = ImageStat.Stat(grayscale).stddev[0]
            if contrast < MIN_CONTRAST:
                raise ImageValidationError("baja calidad")

            processed = fit_to_square(rgb, OUTPUT_SIZE)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            processed.save(output_path, "JPEG", quality=92, optimize=True)

            saved = output_path.read_bytes()
            return {
                "ancho_original": original_width,
                "alto_original": original_height,
                "formato_original": original_format,
                "hash_archivo": sha256(saved),
                "hash_perceptual": str(imagehash.phash(processed)),
            }
    except UnidentifiedImageError as exc:
        raise ImageValidationError("imagen corrupta") from exc


def fit_to_square(image: Image.Image, size: int) -> Image.Image:
    image.thumbnail((size, size))
    canvas = Image.new("RGB", (size, size), (245, 245, 245))
    left = (size - image.width) // 2
    top = (size - image.height) // 2
    canvas.paste(image, (left, top))
    return canvas


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def file_safe_name(value: str) -> str:
    keep = []
    for char in value.lower():
        if char.isalnum():
            keep.append(char)
        elif char in (" ", "-", "_", "."):
            keep.append("_")
    name = "".join(keep).strip("_")
    while "__" in name:
        name = name.replace("__", "_")
    return name[:90] or "imagen"
