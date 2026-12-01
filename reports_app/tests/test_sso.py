"""Unit tests for /sso/ token validation (format must match includes/django_link.php)."""
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from .conftest import b64url, make_php_token

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def assert_rejected(response, text=None):
    assert response.status_code == 400
    body = response.content.decode()
    assert "Sign-in link not accepted" in body  # styled 400 page, not Django's default
    assert "uid" not in response.client.session
    if text:
        assert text in body


# --------------------------------------------------------------------------- required cases

def test_valid_token_creates_session_and_redirects(client, seed):
    response = client.get("/sso/", {"token": make_php_token(2)})
    assert response.status_code == 302
    assert response["Location"] == "/reports/"
    assert client.session["uid"] == 2
    assert client.session["role"] == "member"
    assert client.session["name"] == "Sara Member"
    assert client.get("/reports/").status_code == 200


def test_bad_signature_wrong_secret(client, seed):
    assert_rejected(client.get("/sso/", {"token": make_php_token(2, secret="wrong-secret")}), "could not be verified")


def test_bad_signature_tampered_payload(client, seed):
    token = make_php_token(2)
    payload, signature = token.split(".")
    forged_payload = make_php_token(1).split(".")[0]  # try to become the admin
    assert_rejected(client.get("/sso/", {"token": forged_payload + "." + signature}))


def test_expired_token(client, seed):
    assert_rejected(client.get("/sso/", {"token": make_php_token(2, exp=int(time.time()) - 1)}), "expired")


def test_missing_token(client, seed):
    assert_rejected(client.get("/sso/"), "missing")


def test_empty_token(client, seed):
    assert_rejected(client.get("/sso/", {"token": ""}), "missing")


def test_unknown_uid(client, seed):
    assert_rejected(client.get("/sso/", {"token": make_php_token(999)}), "no longer exists")


def test_role_mismatch(client, seed):
    # Sara is a member; a token claiming admin must be refused even if correctly signed.
    token = make_php_token(2, extra={"role": "admin"})
    assert_rejected(client.get("/sso/", {"token": token}), "does not match")


def test_role_claim_that_matches_is_accepted(client, seed):
    token = make_php_token(1, extra={"role": "admin", "name": "Admin User"})
    assert client.get("/sso/", {"token": token}).status_code == 302


# --------------------------------------------------------------------------- extra hardening

def test_token_can_only_be_used_once(client, seed):
    token = make_php_token(2)
    assert client.get("/sso/", {"token": token}).status_code == 302
    assert_rejected(client.get("/sso/", {"token": token}), "already used")


@pytest.mark.parametrize(
    "token",
    [
        "no-dot-at-all",
        "a.b.c",
        "payload-with-*-star." + "0" * 64,
        ".",
        "x" * 3000,
    ],
)
def test_malformed_tokens(client, seed, token):
    assert_rejected(client.get("/sso/", {"token": token}))


def test_signature_must_be_hex_like_php(client, seed):
    token = make_php_token(2)
    payload, signature = token.split(".")
    assert_rejected(client.get("/sso/", {"token": payload + "." + signature.upper()}))


def test_invalid_json_with_valid_signature(client, seed):
    assert_rejected(client.get("/sso/", {"token": make_php_token(None, raw_payload=b"{not json")}), "invalid data")


@pytest.mark.parametrize(
    "raw",
    [
        b'["array", "not", "object"]',
        b'{"uid": "2", "exp": 9999999999, "jti": "a"}',
        b'{"uid": true, "exp": 9999999999, "jti": "a"}',
        b'{"uid": 2, "jti": "a"}',
        b'{"uid": 2, "exp": 9999999999}',
    ],
)
def test_wrong_claim_types(client, seed, raw):
    assert_rejected(client.get("/sso/", {"token": make_php_token(None, raw_payload=raw)}))


def test_far_future_exp_is_rejected(client, seed):
    assert_rejected(client.get("/sso/", {"token": make_php_token(2, exp=int(time.time()) + 3600)}))


def test_sso_rejects_post(client, seed):
    assert client.post("/sso/", {"token": make_php_token(2)}).status_code == 405


def test_new_login_replaces_old_session(client, seed):
    client.get("/sso/", {"token": make_php_token(1)})
    assert client.session["uid"] == 1
    client.get("/sso/", {"token": make_php_token(2)})
    assert client.session["uid"] == 2


def test_helper_matches_php_base64url():
    # PHP: rtrim(strtr(base64_encode($text), '+/', '-_'), '=')
    assert b64url(b"\xfb\xff") == "-_8"


@pytest.mark.skipif(shutil.which("php") is None, reason="PHP CLI not on PATH")
def test_token_generated_by_real_php_code_is_accepted(client, settings, seed):
    """Runs the team's own make_token() from includes/django_link.php with the test secret."""
    script = (
        "require 'includes/django_link.php';"
        "echo make_token(3, $argv[1]);"
    )
    token = subprocess.run(
        ["php", "-r", script, settings.SHARED_SECRET],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    ).stdout.strip()
    response = client.get("/sso/", {"token": token})
    assert response.status_code == 302
    assert client.session["uid"] == 3
