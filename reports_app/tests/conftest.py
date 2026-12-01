"""
Shared test fixtures.

The test database is an in-memory SQLite database. Its tables are created from the
team's own database.sql (only the MySQL-only AUTO_INCREMENT syntax is translated),
so if the PHP schema ever changes, these tests use the new schema automatically.
"""
import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from datetime import date, timedelta
from pathlib import Path

import pytest
from django.conf import settings
from django.core.cache import cache
from django.db import connection

SCHEMA_FILE = Path(__file__).resolve().parents[2] / "database.sql"


def sqlite_statements_from_schema():
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    statements = []
    for raw in sql.split(";"):
        stmt = raw.strip()
        upper = stmt.upper()
        if not stmt or upper.startswith("CREATE DATABASE") or upper.startswith("USE "):
            continue
        stmt = re.sub(r"\bINT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY\b", "INTEGER PRIMARY KEY AUTOINCREMENT", stmt, flags=re.I)
        statements.append(stmt)
    return statements


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        with connection.cursor() as cursor:
            for stmt in sqlite_statements_from_schema():
                cursor.execute(stmt)


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


# ----------------------------------------------------------------- token helper (same as PHP)

def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def make_php_token(uid, secret=None, exp=None, jti=None, extra=None, raw_payload=None):
    """Build a token exactly like includes/django_link.php make_token()."""
    secret = settings.SHARED_SECRET if secret is None else secret
    if raw_payload is None:
        data = {"uid": uid, "exp": int(time.time()) + 60 if exp is None else exp, "jti": jti or secrets.token_hex(16)}
        if extra:
            data.update(extra)
        raw_payload = json.dumps(data, separators=(",", ":")).encode("utf-8")
    payload = b64url(raw_payload)
    signature = hmac.new(secret.encode("utf-8"), payload.encode("ascii"), hashlib.sha256).hexdigest()
    return payload + "." + signature


# ----------------------------------------------------------------- sample data

TODAY = date.today()


def _d(days):
    return (TODAY + timedelta(days=days)).isoformat()


@pytest.fixture
def seed(db):
    """
    Users: 1 admin, 2 Sara (member), 3 Omar (member), 4 Lina (member, no projects)
    Projects: 1 (Sara+Omar), 2 (Omar only), 3 (admin only)
    """
    rows = {
        "users": [
            "INSERT INTO users (id, full_name, email, password_hash, role) VALUES (1, 'Admin User', 'admin@t.test', 'x', 'admin')",
            "INSERT INTO users (id, full_name, email, password_hash, role) VALUES (2, 'Sara Member', 'sara@t.test', 'x', 'member')",
            "INSERT INTO users (id, full_name, email, password_hash, role) VALUES (3, 'Omar Member', 'omar@t.test', 'x', 'member')",
            "INSERT INTO users (id, full_name, email, password_hash, role) VALUES (4, 'Lina Member', 'lina@t.test', 'x', 'member')",
        ],
        "projects": [
            f"INSERT INTO projects (id, title, description, owner_id, deadline) VALUES (1, 'Web Project', 'd', 2, '{_d(10)}')",
            f"INSERT INTO projects (id, title, description, owner_id, deadline) VALUES (2, 'Database Project', 'd', 3, '{_d(-1)}')",
            "INSERT INTO projects (id, title, description, owner_id, deadline) VALUES (3, 'Admin Secret Project', 'd', 1, NULL)",
        ],
        "members": [
            "INSERT INTO project_members (project_id, user_id) VALUES (1, 2)",
            "INSERT INTO project_members (project_id, user_id) VALUES (1, 3)",
            "INSERT INTO project_members (project_id, user_id) VALUES (2, 3)",
            "INSERT INTO project_members (project_id, user_id) VALUES (3, 1)",
        ],
        "tasks": [
            # project 1
            f"INSERT INTO tasks (id, project_id, title, description, assigned_to, status, priority, due_date) VALUES (1, 1, 'Design schema', 'tables', 2, 'completed', 'high', '{_d(-3)}')",
            f"INSERT INTO tasks (id, project_id, title, description, assigned_to, status, priority, due_date) VALUES (2, 1, 'Build login', 'sessions', 3, 'in_progress', 'high', '{_d(-1)}')",
            f"INSERT INTO tasks (id, project_id, title, description, assigned_to, status, priority, due_date) VALUES (3, 1, 'Dashboard page', 'cards', 2, 'pending', 'medium', '{_d(3)}')",
            "INSERT INTO tasks (id, project_id, title, description, assigned_to, status, priority, due_date) VALUES (4, 1, 'Unassigned chore', NULL, NULL, 'pending', 'low', NULL)",
            # project 2 (Omar only)
            f"INSERT INTO tasks (id, project_id, title, description, assigned_to, status, priority, due_date) VALUES (5, 2, 'Draw ERD', 'entities', 3, 'completed', 'medium', '{_d(-5)}')",
            f"INSERT INTO tasks (id, project_id, title, description, assigned_to, status, priority, due_date) VALUES (6, 2, 'Write SQL', 'joins', 3, 'pending', 'high', '{_d(-2)}')",
            # project 3 (admin only) - includes tricky CSV text
            "INSERT INTO tasks (id, project_id, title, description, assigned_to, status, priority, due_date) VALUES (7, 3, '=HYPERLINK(\"http://evil\")', 'Line one\nLine \"two\", with comma', 1, 'pending', 'low', NULL)",
        ],
    }
    with connection.cursor() as cursor:
        for group in rows.values():
            for stmt in group:
                cursor.execute(stmt)
    return rows


@pytest.fixture
def login(client):
    """login(uid) signs the test client in through the real /sso/ endpoint."""

    def _login(uid):
        response = client.get("/sso/", {"token": make_php_token(uid)})
        assert response.status_code == 302, response.content[:300]
        return client

    return _login
