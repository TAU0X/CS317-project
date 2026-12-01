# Task Hub — Django Reports Layer

This adds the reports part of our CS-317 project. It reads the same MySQL database as the PHP app (`task_hub`) and only reads it — it never changes the schema or the data.

| Page | URL |
|---|---|
| Sign-in from PHP | `http://localhost:8000/sso/?token=...` (opened by `reports_link.php`) |
| Summary (KPIs + charts) | `http://localhost:8000/reports/` |
| Project progress | `http://localhost:8000/reports/projects/` |
| Tasks (filters, sort, search) | `http://localhost:8000/reports/tasks/` |
| Member workload | `http://localhost:8000/reports/members/` |
| CSV export (uses current filters) | `http://localhost:8000/reports/tasks/export.csv` |

## What you need

- XAMPP running Apache and MySQL/MariaDB, with `database.sql` and `sample_data.sql` already imported (see the main `README.md`)
- Python 3.11 or 3.12 (`py --version`)

## Setup (Windows PowerShell)

Run these from the project folder (the one with `manage.py`):

```powershell
cd C:\xampp\htdocs\project-task-hub

# 1. Create and activate a virtual environment
py -3 -m venv .venv
# If PowerShell blocks the next line, run this once first:
#   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\.venv\Scripts\Activate.ps1

# 2. Install packages
python -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Create your .env file from the example
Copy-Item .env.example .env

# 4. Make a Django secret key and copy the output into DJANGO_SECRET_KEY in .env
python -c "import secrets; print(secrets.token_urlsafe(50))"

# 5. Edit .env:
#    - SHARED_SECRET = the exact value of $shared_secret in includes\django_link.php
#    - DB_PASSWORD   = your MySQL password (empty for a default XAMPP install)
notepad .env

# 6. Check the setup and run the tests
python manage.py check
pytest

# 7. Start the server (port 8000, because reports_link.php sends users there)
python manage.py runserver 8000
```

Then sign in to the PHP app at `http://localhost/project-task-hub/login.php` and open `http://localhost/project-task-hub/reports_link.php` (or click Reports if your dashboard links to it).

## Important rules

- **No migrations.** All models are `managed = False`. Do not run `makemigrations` or `migrate`. Sessions are stored in a signed cookie, so Django does not need any table of its own.
- **Never share `.env`.** It holds the database password and the shared secret. `.env.example` only has placeholders.
- **Read-only.** The models refuse `save()` and `delete()`. All changes happen in the PHP app.

## How sign-in works

`reports_link.php` → `includes/django_link.php` → `make_token($user_id, $shared_secret)`:

```
payload   = base64url( {"uid": 2, "exp": <now + 60>, "jti": "<32 hex chars>"} )
signature = hex( HMAC-SHA256(payload, SHARED_SECRET) )
token     = payload + "." + signature
```

Django (`reports_app/sso.py`) rejects the token if it is missing, has the wrong shape, is not valid base64url, has a bad signature (checked with `hmac.compare_digest`), is not valid JSON, has expired, was already used once, belongs to a user that no longer exists, or carries a `role` claim that does not match the database. On success it starts a fresh session and redirects to `/reports/`. On failure it shows a styled 400 page.

## Who sees what

Same rule as the PHP app (`includes/project_access.php`):

- **admin** – every project, task and user
- **member** – only projects they belong to (`project_members`), the tasks inside them, and the people in them

Every query goes through `reports_app/scoping.py`. A member who puts another project's id in the URL gets a 403 page.

The user is re-read from the database on every request, so if an admin changes someone's role or deletes them, their reports session stops working straight away.

## Running the tests

```powershell
pytest
```

Tests use an in-memory SQLite database built from our own `database.sql`, plus a fake shared secret, so they never touch the real database. If PHP is on your PATH, one extra test runs the real `make_token()` from `includes/django_link.php` and checks Django accepts it.

## Files added

```
manage.py
requirements.txt
.env.example
.htaccess                    stops Apache from serving .env and .py files from htdocs
pytest.ini
README_DJANGO.md
SETUP_AND_VERIFY.ps1         one-shot Windows setup + checks (run with -ExecutionPolicy Bypass)
CHANGELOG_FOR_TEAMMATES.md   what was added and what the team still needs to do
DELIVERY_MANIFEST.md         every file in the package and who owns it
config/                      __init__.py, settings.py, settings_test.py, urls.py, wsgi.py
                             (db.php in this folder belongs to the PHP app and is unchanged)
reports_app/                 models, sso, scoping, filters, views, templates, tests
docs/                        QA sheet, ERD, report + template, PDF content + draft PDF,
                             screenshots, slides/demo, reports_link audit, dashboard snippet
```

Quick setup alternative: `powershell -ExecutionPolicy Bypass -File .\SETUP_AND_VERIFY.ps1`

## Troubleshooting

| Problem | Fix |
|---|---|
| `DJANGO_SECRET_KEY is missing` | You have not created `.env`, or it is not next to `manage.py`. |
| `Access denied for user 'root'` | Wrong `DB_PASSWORD` in `.env`. |
| `Can't connect to MySQL server` | Start MySQL in the XAMPP control panel. |
| Every link shows "could not be verified" | `SHARED_SECRET` in `.env` is not exactly the same as in `includes/django_link.php`. |
| "This sign-in link was already used" after refresh | Expected. Each link works once. Open `reports_link.php` again. |
| Port 8000 already in use | Another Django server (for example the old `django_reports` folder) is running. Stop it with Ctrl+C. |
