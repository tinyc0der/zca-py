from __future__ import annotations

import math
from typing import Any

from zca.enums import ThreadType
from zca.errors import ZaloApiError
from zca.media import attachment_file_type, metadata_for_image, metadata_total_size, normalize_attachment_source
from zca.utils import get_file_extension, get_md5_large_file_object, now_ms


def upload_attachment(
    api: Any, sources: Any, thread_id: str, type: ThreadType = ThreadType.User
) -> list[dict[str, Any]]:
    if not sources:
        raise ZaloApiError("Missing sources")
    if not isinstance(sources, list):
        sources = [sources]
    if len(sources) == 0:
        raise ZaloApiError("Missing sources")
    if not thread_id:
        raise ZaloApiError("Missing threadId")

    ctx = api.ctx
    sharefile = ctx.settings.get("features", {}).get("sharefile", {})
    max_file = int(sharefile.get("max_file", 50))
    max_size_mb = int(sharefile.get("max_size_share_file_v3", 1024))
    chunk_size = int(sharefile.get("chunk_size_file", 512 * 1024))
    restricted_ext = set(sharefile.get("restricted_ext_file", []))
    if len(sources) > max_file:
        raise ZaloApiError("Exceed maximum file of " + str(max_file))

    results: list[dict[str, Any]] = []
    client_id = now_ms()
    for source in sources:
        data, filename, metadata = normalize_attachment_source(source)
        ext = get_file_extension(filename).lower()
        if ext in restricted_ext:
            raise ZaloApiError(f'File extension "{ext}" is not allowed')
        total_size = metadata_total_size(metadata) or len(data)
        if total_size > max_size_mb * 1024 * 1024:
            raise ZaloApiError(f"File {filename} size exceed maximum size of {max_size_mb}MB")
        file_type = attachment_file_type(filename)
        total_chunk = max(1, math.ceil(total_size / chunk_size))
        base = {
            "finished": True,
            "clientFileId": client_id,
            "chunkId": total_chunk,
            "fileType": "others" if file_type == "gif" else file_type,
            "totalSize": total_size,
            "fileName": filename,
        }
        client_id += 1
        if file_type == "image":
            image_data = metadata_for_image(ctx, source, filename, metadata)
            results.append(
                {
                    **base,
                    "fileType": "image",
                    "width": image_data["width"],
                    "height": image_data["height"],
                    "hdSize": total_size,
                    "normalUrl": "",
                    "hdUrl": "",
                    "thumbUrl": "",
                    "photoId": "-1",
                }
            )
        else:
            checksum = get_md5_large_file_object({"data": data}, total_size)["data"]
            file_id = str(client_id)
            result = {
                **base,
                "fileType": "video" if file_type == "video" else "others",
                "fileUrl": "",
                "fileId": file_id,
                "checksum": checksum,
            }
            if file_type in {"video", "others"}:
                ctx.upload_callbacks.set(file_id, lambda _data: None)
            results.append(result)
    return results


uploadAttachment = upload_attachment
