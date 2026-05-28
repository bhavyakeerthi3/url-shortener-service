"""Base62 short-code generation."""

import hashlib
import string

BASE62_CHARS = string.ascii_uppercase + string.ascii_lowercase + string.digits


def to_base62(number: int) -> str:
    """Convert a non-negative integer to Base62."""
    if number < 0:
        raise ValueError("number must be non-negative")

    if number == 0:
        return BASE62_CHARS[0]

    result = []
    while number > 0:
        result.append(BASE62_CHARS[number % 62])
        number //= 62

    return "".join(reversed(result))


def generate_short_code(long_url: str, length: int = 7, salt: int = 0) -> str:
    """
    Generate a deterministic, URL-safe Base62 code.

    Seven Base62 characters provide about 3.5 trillion possible values while
    staying compact enough to be human-friendly.
    """
    if length <= 0:
        raise ValueError("length must be positive")

    payload = f"{long_url}:{salt}" if salt else long_url
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    hash_int = int(digest[:12], 16)
    short_code = to_base62(hash_int)

    return short_code[:length].rjust(length, BASE62_CHARS[0])
