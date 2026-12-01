"""
Validation of the sign-in token created by the PHP app (includes/django_link.php).

Exact PHP format (PHP is the source of truth):

    data      = json_encode({"uid": int, "exp": int unix seconds (time() + 60), "jti": 32 hex chars})
    payload   = base64url(data)                          # no "=" padding
    signature = hash_hmac('sha256', payload, secret)     # lowercase HEX, 64 chars
    token     = payload + "." + signature

The PHP token has no role or name. Role and name are always read from the database.
If a future token does carry a "role" claim, it must match the database role.
"""
import base64
import binascii
import hashlib
import hmac
import json
import re
import time

from django.core.cache import cache

from .models import User

_BASE64URL_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_HEX_SIGNATURE_RE = re.compile(r"^[0-9a-f]{64}$")
_MAX_TOKEN_LENGTH = 2048

# Friendly messages shown on the 400 page. Codes are logged; messages never include token data.
MESSAGES = {
    "missing": "The sign-in link is missing its token.",
    "malformed": "The sign-in link is damaged or incomplete.",
    "bad_signature": "The sign-in link could not be verified.",
    "bad_payload": "The sign-in link contains invalid data.",
    "expired": "The sign-in link has expired. Links work for 60 seconds.",
    "replayed": "This sign-in link was already used. Each link works only once.",
    "unknown_user": "The account in this sign-in link no longer exists.",
    "role_mismatch": "The role in this sign-in link does not match your account.",
}


class SSOError(Exception):
    """Raised when a token must be rejected. `code` is one of MESSAGES' keys."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code

    @property
    def message(self):
        return MESSAGES.get(self.code, "The sign-in link is not valid.")


def _b64url_decode(text):
    if not _BASE64URL_RE.match(text):
        raise SSOError("malformed")
    padded = text + "=" * (-len(text) % 4)
    try:
        return base64.urlsafe_b64decode(padded.encode("ascii"))
    except (binascii.Error, ValueError):
        raise SSOError("malformed")


def _is_int(value):
    # bool is a subclass of int in Python; PHP never sends true/false here.
    return isinstance(value, int) and not isinstance(value, bool)


def verify_token(token, secret, now=None, max_lifetime=120):
    """
    Check format, signature and expiry. Returns the claims dict.
    Does not touch the database and does not mark the token as used.
    """
    if not token:
        raise SSOError("missing")
    if len(token) > _MAX_TOKEN_LENGTH or token.count(".") != 1:
        raise SSOError("malformed")

    payload, signature = token.split(".")
    if not payload or not _BASE64URL_RE.match(payload):
        raise SSOError("malformed")
    if not _HEX_SIGNATURE_RE.match(signature):
        raise SSOError("bad_signature")

    expected = hmac.new(secret.encode("utf-8"), payload.encode("ascii"), hashlib.sha256).hexdigest()
    # Constant-time comparison (both values are ASCII bytes).
    if not hmac.compare_digest(expected.encode("ascii"), signature.encode("ascii")):
        raise SSOError("bad_signature")

    # Only decode JSON after the signature is proven, so attackers cannot probe the parser.
    raw = _b64url_decode(payload)
    try:
        claims = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise SSOError("bad_payload")

    if not isinstance(claims, dict):
        raise SSOError("bad_payload")
    uid = claims.get("uid")
    exp = claims.get("exp")
    jti = claims.get("jti")
    if not _is_int(uid) or uid <= 0 or not _is_int(exp):
        raise SSOError("bad_payload")
    if not isinstance(jti, str) or not 1 <= len(jti) <= 64:
        raise SSOError("bad_payload")
    if "role" in claims and not isinstance(claims["role"], str):
        raise SSOError("bad_payload")

    now = int(time.time()) if now is None else now  # unix seconds are UTC by definition
    if exp < now:
        raise SSOError("expired")
    if exp - now > max_lifetime:
        # PHP always uses 60 seconds; a far-future exp means the token was not made by our PHP code.
        raise SSOError("bad_payload")

    return claims


def resolve_user(claims):
    """Find the user in the database and compare the optional role claim."""
    user = User.objects.filter(id=claims["uid"]).first()
    if user is None:
        raise SSOError("unknown_user")
    if "role" in claims and claims["role"] != user.role:
        raise SSOError("role_mismatch")
    return user


def consume_jti(claims):
    """Mark the token as used. Returns False if it was used before (replay)."""
    key = "sso-jti:" + hashlib.sha256(claims["jti"].encode("utf-8")).hexdigest()
    # Keep the marker a little longer than the token can live.
    return cache.add(key, 1, timeout=300)


def authenticate_token(token, secret, now=None, max_lifetime=120):
    """Full check used by the /sso/ view. Returns a User or raises SSOError."""
    claims = verify_token(token, secret, now=now, max_lifetime=max_lifetime)
    user = resolve_user(claims)
    if not consume_jti(claims):
        raise SSOError("replayed")
    return user
