from __future__ import annotations

import base64
import hashlib
import json
import random
import string
import urllib.parse
import zlib
from typing import Any

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.padding import PKCS7

from .errors import ZaloApiError

_ZERO_IV = b"\x00" * 16


def _pkcs7_pad(data: bytes) -> bytes:
    padder = PKCS7(128).padder()
    return padder.update(data) + padder.finalize()


def _pkcs7_unpad(data: bytes) -> bytes:
    unpadder = PKCS7(128).unpadder()
    return unpadder.update(data) + unpadder.finalize()


def _aes_cbc_encrypt(key: bytes, data: bytes) -> bytes:
    encryptor = Cipher(algorithms.AES(key), modes.CBC(_ZERO_IV)).encryptor()
    return encryptor.update(_pkcs7_pad(data)) + encryptor.finalize()


def _aes_cbc_decrypt(key: bytes, data: bytes) -> bytes:
    decryptor = Cipher(algorithms.AES(key), modes.CBC(_ZERO_IV)).decryptor()
    return _pkcs7_unpad(decryptor.update(data) + decryptor.finalize())


def encode_aes(secret_key: str, data: str | bytes, retry: int = 0) -> str | None:
    try:
        key = base64.b64decode(secret_key)
        raw = data.encode() if isinstance(data, str) else data
        return base64.b64encode(_aes_cbc_encrypt(key, raw)).decode()
    except Exception:
        return encode_aes(secret_key, data, retry + 1) if retry < 3 else None


def decode_aes(secret_key: str, data: str, retry: int = 0) -> str | None:
    try:
        key = base64.b64decode(secret_key)
        ciphertext = base64.b64decode(urllib.parse.unquote(data))
        return _aes_cbc_decrypt(key, ciphertext).decode()
    except Exception:
        return decode_aes(secret_key, data, retry + 1) if retry < 3 else None


def decrypt_resp(key: str, data: str) -> dict[str, Any] | str | None:
    decoded = decode_resp_aes(key, data)
    if decoded is None:
        return None
    try:
        value = json.loads(decoded)
    except json.JSONDecodeError:
        return decoded
    return value if isinstance(value, dict) else value


def decode_resp_aes(key: str, data: str) -> str | None:
    try:
        ciphertext = base64.b64decode(urllib.parse.unquote(data))
        return _aes_cbc_decrypt(key.encode(), ciphertext).decode()
    except Exception:
        return None


class ParamsEncryptor:
    enc_ver = "v2"

    def __init__(self, *, type: int, imei: str, firstLaunchTime: int) -> None:
        self.zcid: str | None = None
        self.zcid_ext = self.random_string()
        self.encrypt_key: str | None = None
        self.create_zcid(type, imei, firstLaunchTime)
        self.create_encrypt_key()

    def get_encrypt_key(self) -> str:
        if not self.encrypt_key:
            raise ZaloApiError("getEncryptKey: didn't create encryptKey yet")
        return self.encrypt_key

    getEncryptKey = get_encrypt_key

    def create_zcid(self, type: int, imei: str, first_launch_time: int) -> None:
        if not type or not imei or not first_launch_time:
            raise ZaloApiError("createZcid: missing params")
        msg = f"{type},{imei},{first_launch_time}"
        self.zcid = self.encode_aes("3FC4F0D2AB50057BCE0D90D9187A22B1", msg, "hex", True)

    createZcid = create_zcid

    def create_encrypt_key(self, attempt: int = 0) -> bool:
        if not self.zcid or not self.zcid_ext:
            raise ZaloApiError("createEncryptKey: zcid or zcid_ext is null")
        try:
            digest = hashlib.md5(self.zcid_ext.encode()).hexdigest().upper()
            processed_digest = self.process_str(digest)
            processed_zcid = self.process_str(self.zcid)
            even_digest = processed_digest["even"]
            even_zcid = processed_zcid["even"]
            odd_zcid = processed_zcid["odd"]
            if even_digest and even_zcid and odd_zcid:
                self.encrypt_key = (
                    "".join(even_digest[:8]) + "".join(even_zcid[:12]) + "".join(reversed(odd_zcid[-12:]))
                )
                return True
        except Exception:
            pass
        if attempt < 3:
            return self.create_encrypt_key(attempt + 1)
        return False

    createEncryptKey = create_encrypt_key

    def get_params(self) -> dict[str, str] | None:
        if not self.zcid:
            return None
        return {"zcid": self.zcid, "zcid_ext": self.zcid_ext, "enc_ver": self.enc_ver}

    getParams = get_params

    @staticmethod
    def process_str(value: str) -> dict[str, list[str] | None]:
        if not value or not isinstance(value, str):
            return {"even": None, "odd": None}
        even: list[str] = []
        odd: list[str] = []
        for index, char in enumerate(value):
            (even if index % 2 == 0 else odd).append(char)
        return {"even": even, "odd": odd}

    processStr = process_str

    @staticmethod
    def random_string(min_len: int | None = None, max_len: int | None = None) -> str:
        start = min_len or 6
        end = max_len if max_len and min_len and max_len > min_len else 12
        length = random.randint(start, end)
        alphabet = string.hexdigits.lower()[:16]
        return "".join(random.choice(alphabet) for _ in range(length))

    randomString = random_string

    @staticmethod
    def encode_aes(key: str, message: str, type: str, uppercase: bool, retry: int = 0) -> str | None:
        if not message:
            return None
        try:
            ciphertext = _aes_cbc_encrypt(key.encode(), message.encode())
            if type == "hex":
                encoded = ciphertext.hex()
            elif type == "base64":
                encoded = base64.b64encode(ciphertext).decode()
            else:
                raise ValueError(f"Unsupported encoding type: {type}")
            return encoded.upper() if uppercase else encoded
        except Exception:
            return ParamsEncryptor.encode_aes(key, message, type, uppercase, retry + 1) if retry < 3 else None

    encodeAES = encode_aes


def decode_event_data(parsed: dict[str, Any], cipher_key: str | None = None) -> Any:
    if not isinstance(parsed.get("data"), str):
        raise ZaloApiError(f"Invalid data, expected string but got {type(parsed.get('data')).__name__}")
    if not isinstance(parsed.get("encrypt"), int):
        raise ZaloApiError(f"Invalid encrypt type, expected number but got {type(parsed.get('encrypt')).__name__}")
    encrypt_type = parsed["encrypt"]
    if encrypt_type < 0 or encrypt_type > 3:
        raise ZaloApiError(f"Invalid encrypt type, expected 0-3 but got {encrypt_type}")

    raw_data = parsed["data"]
    if encrypt_type == 0:
        return json.loads(raw_data)

    decoded = base64.b64decode(raw_data if encrypt_type == 1 else urllib.parse.unquote(raw_data))
    decrypted = decoded
    if encrypt_type != 1:
        if not cipher_key or len(decoded) < 48:
            raise ZaloApiError("Invalid data length or missing cipher key")
        key = base64.b64decode(cipher_key)
        nonce = decoded[:16]
        associated_data = decoded[16:32]
        ciphertext_and_tag = decoded[32:]
        decrypted = AESGCM(key).decrypt(nonce, ciphertext_and_tag, associated_data)

    plain = decrypted if encrypt_type == 3 else zlib.decompress(decrypted)
    return json.loads(plain.decode())


encodeAES = encode_aes
decodeAES = decode_aes
decryptResp = decrypt_resp
decodeEventData = decode_event_data
