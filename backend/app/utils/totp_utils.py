import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote


def create_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("utf-8").rstrip("=")


def build_otpauth_uri(secret: str, email: str, issuer: str = "Nova AI") -> str:
    label = quote(f"{issuer}:{email}")
    issuer_param = quote(issuer)
    return f"otpauth://totp/{label}?secret={secret}&issuer={issuer_param}&algorithm=SHA1&digits=6&period=30"


def build_qr_code_url(otpauth_uri: str) -> str:
    return f"https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=12&data={quote(otpauth_uri, safe='')}"


def _hotp(secret: str, counter: int, digits: int = 6) -> str:
    padded_secret = secret + "=" * ((8 - len(secret) % 8) % 8)
    key = base64.b32decode(padded_secret, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(code % (10 ** digits)).zfill(digits)


def verify_totp(secret: str, code: str, window: int = 1) -> bool:
    clean_code = "".join(ch for ch in str(code) if ch.isdigit())
    if len(clean_code) != 6:
        return False
    counter = int(time.time() // 30)
    return any(hmac.compare_digest(_hotp(secret, counter + offset), clean_code) for offset in range(-window, window + 1))
