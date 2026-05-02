from __future__ import annotations

from pathlib import Path
from typing import Any

from .errors import ZaloApiError, ZaloApiMissingImageMetadataGetter
from .utils import get_file_extension, get_file_name, get_file_size, get_md5_large_file_object

IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
VIDEO_EXTENSIONS = {"mp4"}
GIF_EXTENSIONS = {"gif"}


def normalize_attachment_source(source: Any) -> tuple[bytes, str, dict[str, Any]]:
    if isinstance(source, str):
        path = Path(source)
        if not path.exists():
            raise ZaloApiError("File not found")
        return path.read_bytes(), path.name, {"totalSize": path.stat().st_size}
    if isinstance(source, dict):
        data = source.get("data")
        filename = source.get("filename")
        metadata = source.get("metadata") or {}
        if not isinstance(data, (bytes, bytearray)):
            raise ZaloApiError("Invalid source type")
        if not filename:
            raise ZaloApiError("Missing filename")
        if "totalSize" not in metadata and "total_size" not in metadata:
            metadata["totalSize"] = len(data)
        return bytes(data), str(filename), metadata
    raise ZaloApiError("Invalid source type")


def attachment_file_type(filename: str) -> str:
    ext = get_file_extension(filename).lower()
    if ext in IMAGE_EXTENSIONS:
        return "image"
    if ext in VIDEO_EXTENSIONS:
        return "video"
    if ext in GIF_EXTENSIONS:
        return "gif"
    return "others"


def metadata_total_size(metadata: dict[str, Any]) -> int:
    return int(metadata.get("totalSize", metadata.get("total_size", metadata.get("size", 0))))


def metadata_for_image(ctx: Any, source: Any, filename: str, metadata: dict[str, Any]) -> dict[str, Any]:
    if metadata.get("width") is not None and metadata.get("height") is not None:
        return {
            "fileName": filename,
            "totalSize": metadata_total_size(metadata),
            "width": int(metadata["width"]),
            "height": int(metadata["height"]),
        }
    if isinstance(source, str):
        getter = getattr(ctx.options, "image_metadata_getter", None)
        if getter is None:
            raise ZaloApiMissingImageMetadataGetter()
        image_data = getter(source)
        if not image_data:
            raise ZaloApiError("Failed to get image metadata")
        return {
            "fileName": get_file_name(source),
            "totalSize": int(image_data.get("size", image_data.get("totalSize", image_data.get("total_size", 0)))),
            "width": int(image_data["width"]),
            "height": int(image_data["height"]),
        }
    raise ZaloApiMissingImageMetadataGetter()


__all__ = [
    "IMAGE_EXTENSIONS",
    "VIDEO_EXTENSIONS",
    "GIF_EXTENSIONS",
    "attachment_file_type",
    "get_file_size",
    "get_md5_large_file_object",
    "metadata_for_image",
    "normalize_attachment_source",
]
