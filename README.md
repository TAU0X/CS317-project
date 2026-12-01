# Student Task & Project Hub

Our CS-317 project. Students make projects, add members and give tasks to each other.
The main app is PHP + MySQL + Bootstrap + jQuery. The Reports page is made with Django.

## What you need

- XAMPP (Apache and PHP)
- MySQL
- Python 3

## How to run it

1. Copy the folder `project-task-hub` into `C:\xampp\htdocs\`.
2. Start Apache (and MySQL) in XAMPP.
3. Run the two SQL files in this order:

       mysql -u root -p < database.sql
       mysql -u root -p < sample_data.sql

4. Open `config/db.php` and put your MySQL password in `$password`.
5. Open http://localhost/project-task-hub/login.php

## How to run the Reports (Django)

The reports app is the Django project in this folder (`manage.py`, `config/`, `reports_app/`).
Full steps are in `README_DJANGO.md`. Quick version (Windows PowerShell, in this folder):

    powershell -ExecutionPolicy Bypass -File .\SETUP_AND_VERIFY.ps1
    .\.venv\Scripts\python.exe manage.py runserver 8000

The first run creates `.env`: put your MySQL password in `DB_PASSWORD`, and make
`SHARED_SECRET` the same as `$shared_secret` in `includes/django_link.php`.
The `django_reports/` folder is not used by this setup.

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

## Deploy

Upload the PHP files to a PHP + MySQL host and import the two SQL files.
For Django, set `DEBUG=False` and add your domain in `settings.py`. Use HTTPS and a new `SHARED_SECRET`.
