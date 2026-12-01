"""
Django settings for the Task Hub reports layer.

All secrets come from the .env file next to manage.py. Nothing secret is stored in this file.
The database schema belongs to the PHP app: every model is unmanaged and there are no migrations.
"""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_required(name):
    """Read a required setting. The error message names the variable but never shows a value."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"{name} is missing. Copy .env.example to .env and fill it in.")
    return value


SECRET_KEY = env_required("DJANGO_SECRET_KEY")

# Must be identical to $shared_secret in includes/django_link.php (PHP side).
SHARED_SECRET = env_required("SHARED_SECRET")

DEBUG = os.environ.get("DEBUG", "False").strip().lower() == "true"
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

# Base URL of the PHP app, used for "Back to Task Hub" and "Sign in" links.
PHP_BASE_URL = os.environ.get("PHP_BASE_URL", "http://localhost/project-task-hub").rstrip("/")

# PHP issues tokens that live 60 seconds. Anything claiming a longer life is rejected.
SSO_MAX_TOKEN_LIFETIME = 120

INSTALLED_APPS = [
    "reports_app.apps.ReportsAppConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.csrf",
                "reports_app.context_processors.report_context",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("DB_NAME", "task_hub"),
        "USER": os.environ.get("DB_USER", "root"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "3306"),
        "OPTIONS": {"charset": "utf8mb4"},
    }
}

# Sessions are stored in a signed cookie, so Django never needs its own table in task_hub.
SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
SESSION_COOKIE_NAME = "taskhub_reports_session"
SESSION_COOKIE_AGE = 60 * 60  # 1 hour
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_NAME = "taskhub_reports_csrftoken"
CSRF_COOKIE_SAMESITE = "Lax"

X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

# In-memory cache. Used to remember which SSO tokens (jti) were already used.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "taskhub-reports",
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Riyadh"
USE_I18N = False
# The PHP app stores naive local dates/times, so Django reads them the same way.
USE_TZ = False

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

# project_members has a composite primary key. Django 4.2 cannot express that, so the
# ProjectMember model marks its project FK as primary key (see models.py). The warning
# that suggests a OneToOneField does not apply to this read-only mapping.
SILENCED_SYSTEM_CHECKS = ["fields.W342"]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"reports_app": {"handlers": ["console"], "level": "INFO"}},
}
