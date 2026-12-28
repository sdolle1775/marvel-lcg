"""Small copies of card artwork for pages that show many cards at once."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import uuid

from PIL import Image, ImageOps

THUMBNAIL_WIDTH = 360


def load_thumbnail(image_data: bytes, folder: Path) -> bytes:
    """Return a stored small copy, creating it once per source image.

    The file name is the hash of the source, so changed artwork gets a new copy.
    Any failure returns the original image: a large picture beats a missing one.
    """
    try:
        name = f"{sha256(image_data).hexdigest()}-{THUMBNAIL_WIDTH}.jpg"
        path = folder / name
        if path.exists():
            return path.read_bytes()
        with Image.open(BytesIO(image_data)) as source:
            has_alpha = "A" in source.getbands() or "transparency" in source.info
            if has_alpha or source.width <= THUMBNAIL_WIDTH:
                return image_data
            profile = source.info.get("icc_profile")
            image = ImageOps.exif_transpose(source).convert("RGB")
        height = round(image.height * THUMBNAIL_WIDTH / image.width)
        image = image.resize((THUMBNAIL_WIDTH, height), Image.Resampling.LANCZOS)
        output = BytesIO()
        image.save(output, format="JPEG", quality=85, optimize=True, icc_profile=profile)
        data = output.getvalue()
    except (OSError, ValueError):
        return image_data
    try:
        folder.mkdir(parents=True, exist_ok=True)
        temporary = folder / f".{name}.{uuid.uuid4().hex}.tmp"
        temporary.write_bytes(data)
        os.replace(temporary, path)
    except OSError:
        pass
    return data
