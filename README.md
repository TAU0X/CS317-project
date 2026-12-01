# Student Task & Project Hub

Our CS-317 project. Students make projects, add members and give tasks to each other.
The main app is PHP + MySQL + Bootstrap + jQuery. The Reports pages are made with Django.

## What you need

- XAMPP (Apache, PHP and MySQL)
- Python 3.11 or 3.12
- Django packages: listed in `requirements.txt` (Django 4.2, PyMySQL, python-dotenv, pytest, pytest-django)

## How to run the PHP app

1. Download or clone this repo: https://github.com/TAU0X/CS317-project
2. Rename the folder to `project-task-hub` and copy it into `C:\xampp\htdocs\`.
3. Start Apache and MySQL in XAMPP.
4. Import the two SQL files in this order (phpMyAdmin or the command line):

       mysql -u root -p < database.sql
       mysql -u root -p < sample_data.sql

5. If your MySQL has a password, put it in `$password` in `config/db.php`. A default XAMPP has none.
6. Open http://localhost/project-task-hub/login.php

## How to run the Reports (Django)

Open PowerShell in the project folder (the one with `manage.py`) and run:

    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env
    python -c "import secrets; print(secrets.token_urlsafe(50))"

Open `.env` and fill in:

- `DJANGO_SECRET_KEY`: the random text printed by the last command
- `SHARED_SECRET`: the same value as `$shared_secret` in `includes/django_link.php`
- `DB_PASSWORD`: your MySQL password (empty on a default XAMPP)

Then start Django on port 8000:

    python manage.py runserver 8000

Log in to the PHP app and click Reports. More details are in `README_DJANGO.md`.

The `django_reports/` folder is an older copy and is not used.

## Test accounts

The password for all of them is `Password123`.

- admin@taskhub.test (admin)
- sara@taskhub.test (member)
- omar@taskhub.test (member)

## How PHP and Django work together

When you click Reports, PHP makes a small signed token and sends you to Django.
The token lasts 60 seconds and can be used only once.
Django checks it, then finds the user in the database. Admins see all projects. Members see only their own.

## Security

- Passwords are hashed
- Queries use prepared statements
- All output is escaped
- The server checks permissions
- 5 wrong passwords lock the login for 60 seconds
- Secret files (`.env`) are not in the repo

## Deploy

GitHub only stores the code. It cannot run PHP or Django.
To put it online, upload the PHP files to a PHP + MySQL host and import the two SQL files.
For Django, set `DEBUG=False`, add your domain to `ALLOWED_HOSTS` in `config/settings.py`, use HTTPS and a new `SHARED_SECRET`.