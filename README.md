# Student Enrollment Management System

A web application where students enroll in courses by department and an admin
manages courses. Built with Python, Flask, SQLite, HTML and CSS.

## Features
- Sign up, log in and log out, with separate admin and student roles
- Sign-up needs a strong password (8 to 64 characters, capital letter, small letter, number, symbol, no spaces)
- Admin: add, edit and soft delete courses, view dashboard statistics
- Student: browse courses by department, enroll, view My Courses, drop a course
- Student: view the enrollment history (current and dropped courses)

## Requirements
- Python 3.11 or newer

## Setup (Windows)

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python database.py
python seed_departments.py
python create_admin.py
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

`create_admin.py` creates the admin account (see the file for the details).
Change the admin password before any public deployment.

## Run the tests

```
pip install -r requirements-dev.txt
pytest tests -q
```

All 140 tests should pass.

## Project structure

- `app.py`: starts the application
- `config.py`: application settings
- `database.py`: database connection and tables
- `modules/auth_module/`: Module 1, authentication
- `modules/course_module/`: Module 2, admin course management
- `modules/student_module/`: Module 3, student course search and enrollment
- `modules/history_module/`: Module 4, student enrollment history
- `templates/` and `static/`: shared pages and styles
- `scripts/smoke_test.py`: smoke test used by the pipeline
- `tests/`: automated tests
- `.github/workflows/`: CI/CD pipeline (`staging.yaml` and `production.yaml`)
- `CHANGELOG.md`: changes of every version

## Versions

See `CHANGELOG.md`. Releases are created by pushing a tag such as `v2.0`.
A new feature or module increases the MAJOR number, and a fix increases the
MINOR number.

## Team

Samia Sohail and Sehar Waseem
