# Changelog

Versioning rule: a new feature or module increases the MAJOR number,
and a bug fix increases the MINOR number.

## v2.5 - December 3, 2026

### Security & CI/CD
- Removed hard-coded `SECRET_KEY` and default `ADMIN_PASSWORD` from `config.py` and `create_admin.py` (PR #45, commit `52ffee5`).
- Added `reset_admin_password.py` utility script and `.env.example` environment template.
- Updated `scripts/smoke_test.py` to require `ADMIN_PASSWORD` from the environment instead of using a hard-coded default.
- Updated staging workflow (`staging.yml`) to generate per-run `SECRET_KEY` and `ADMIN_PASSWORD` secrets for admin creation and smoke testing (PR #46).

### Database & Codebase Cleanup
- Simplified `database.py` and `seed_departments.py` by removing unused admission criteria fields (`required_qualification`, `allowed_backgrounds`, `score_type`, `min_score`, `seats`, and `program_id`) to match the current active scope.
- Removed the unused `seed_enrollment.py` helper script.

### Tests
- 140 automated tests (pytest)

## v2.4 - December 2, 2026

User interface redesign (CR-011).

### Changed
- New look for all pages: layout, colors, navigation bar, tables and forms
- Same features and same behavior as v2.3, only the appearance changed

### Tests
- 140 automated tests (pytest)

## v2.3 - December 1, 2026

Code review and cleanup of the course and history modules (CR-010).

### Changed
- The course module (admin pages) and the history page now use a connection
  that is always closed, even when an error happens
- Database errors in the course module and the history page now show the
  message "Something went wrong. Please try again." instead of a server error
- Fee and capacity validation moved into one shared helper, and the add and
  edit course code was split into smaller functions
- Add course now checks that the selected department really exists

### Tests
- 140 automated tests (pytest)

## v2.2 - December 1, 2026

Bug fix release for simultaneous updates (BUG-002, CR-009).

### Fixed
- Two students pressing Enroll at the same moment could both take the last
  seat of a course. The database is now locked first, so the second student
  is told the course is full.
- An admin lowering a course capacity at the same moment a student enrolled
  could leave more students enrolled than seats. The course edit now locks
  the database first.

### Tests
- 140 automated tests (pytest)

## v2.1 - November 30, 2026

Bug fix release for sign-up, login and database error handling (BUG-001, CR-008).

### Fixed
- Sign-up accepted any password with 6 or more characters. New passwords now need
  8 to 64 characters, a capital letter, a small letter, a number, a symbol and no
  spaces. The name is limited to 100 characters and the e-mail to 254 characters.
  The sign-up page shows the password rules.
- Login did not check empty fields. It now shows a message if the e-mail or the
  password is empty.
- A database error in sign-up, login or in the student pages (catalog, enroll,
  drop, My Courses and the two confirmation pages) could show a server error
  page. These pages now show a clear message, and the database connection is
  always closed.
- A wrong course id or enrollment id now shows a clear message.

### Notes
- Existing users can still log in with their old password. The new password rules
  apply to new sign-ups only.
- The administrator account created by create_admin.py works as before.

### Tests
- 138 automated tests (pytest)

## v2.0 - November 29, 2026

New module: Student Enrollment History (Module 4).

### Added
- My History page (/student/history) with current and dropped courses in separate sections
- Courses removed by the admin stay in the history with the note "Course removed by admin"
- My History link in the student navigation bar
- 15 new tests: unit, integration and end-to-end tests across Modules 1 to 4

### Known limits
- The dropped section shows the enrollment date, not the drop date (the database does not store it)
- Completed courses are not included (CR-007, deferred)
- Admission criteria enforcement and restoring removed courses are deferred (CR-002, CR-006)

## v1.1 - November 28, 2026

Minor release with server-side fee validation fix and workflow split.

### Fixed
- Reject `nan` and infinite (`inf`) values for course fee in add and edit
  course routes (CR-004)

### Changed
- Split GitHub Actions workflow into `staging.yaml` and `production.yaml`
  (CR-003)
- Updated automated test suite to 91 passing tests (pytest)

## v1.0 - November 24, 2026

First stable release (MVP).

### Added
- Module 1: User authentication (signup, login, logout, hashed passwords, role checks)
- Module 2: Admin course management (course list with filters, add, edit,
  soft delete, admin dashboard)
- Module 3: Student enrollment (course catalog, department filter, seats left,
  enroll, My Courses, drop, confirmation pages)
- Database with 20 departments and BS, MS and PhD programs
- Home page, custom 404 and 500 error pages
- 90 automated tests (pytest)
- CI/CD pipeline with GitHub Actions (build, test, package, staging smoke test,
  release on tag)

### Known limits
- Enrollment history (Module 4) is planned for v2.0.
- Admission criteria enforcement is planned for a later version.
