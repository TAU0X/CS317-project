"""
Settings used only by pytest.

Tests run on a throwaway SQLite database built from the team's own database.sql,
so they never touch the real task_hub database and never read the real SHARED_SECRET.
"""
import os

# Set test values before the main settings load .env (load_dotenv never overrides existing values).
os.environ["DJANGO_SECRET_KEY"] = "test-only-django-secret-key"
os.environ["SHARED_SECRET"] = "test-only-shared-secret"

from .settings import *  # noqa: E402,F401,F403

SECRET_KEY = "test-only-django-secret-key"
SHARED_SECRET = "test-only-shared-secret"
DEBUG = False

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

PHP_BASE_URL = "http://localhost/project-task-hub"
LOGGING = {"version": 1, "disable_existing_loggers": False}
