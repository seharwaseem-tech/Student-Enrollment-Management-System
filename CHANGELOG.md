# Changelog

Versioning rule: a new feature or module increases the MAJOR number,
and a bug fix increases the MINOR number.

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
