import base64
import hashlib
import hmac
import json
import time

from django.conf import settings
from django.core.cache import cache


def check_token(token):
    if token.count(".") != 1:
        raise ValueError("bad format")

    payload, signature = token.split(".")

    expected = hmac.new(settings.SHARED_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise ValueError("bad signature")

    padded = payload + "=" * (-len(payload) % 4)
    data = json.loads(base64.urlsafe_b64decode(padded))

    if not isinstance(data["uid"], int) or not isinstance(data["exp"], int):
        raise ValueError("bad data")

    if data["exp"] < time.time():
        raise ValueError("expired")

    if not cache.add("used-" + str(data["jti"]), 1, timeout=120):
        raise ValueError("already used")

    return data["uid"]
