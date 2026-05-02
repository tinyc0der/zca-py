from __future__ import annotations


class ZaloApiError(Exception):
    """Base error matching zca-js runtime behavior."""

    name = "ZcaApiError"

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code

    def __str__(self) -> str:
        return self.message


class ZaloApiMissingImageMetadataGetter(ZaloApiError):
    name = "ZaloApiMissingImageMetadataGetter"

    def __init__(self) -> None:
        super().__init__("Missing `imageMetadataGetter`. Please provide it in the Zalo object options.")


class ZaloApiLoginQRAborted(ZaloApiError):
    name = "ZaloApiLoginQRAborted"

    def __init__(self, message: str = "Operation aborted") -> None:
        super().__init__(message)


class ZaloApiLoginQRDeclined(ZaloApiError):
    name = "ZaloApiLoginQRDeclined"

    def __init__(self, message: str = "Login QR request declined") -> None:
        super().__init__(message)
