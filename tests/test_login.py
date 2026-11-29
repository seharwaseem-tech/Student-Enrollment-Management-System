"""
Module 1: Login tests (login, logout, access control, 404 page).
 
Every test has the same 2 steps:
    1. DO something   (open a page or send a form)
    2. CHECK the result with assert
 
Test accounts (created by conftest.py):
    student@test.com / student123
    admin@test.com   / admin123
"""


import sqlite3
import sys


# ---------- Login ----------
 
def test_login_success_shows_dashboard(client):
    # 1. Do: log in with the correct email and password
    response = client.post(
        "/login",
        data={"email": "student@test.com", "password": "student123"},
        follow_redirects=True,
    )
 
    # 2. Check: the dashboard is shown
    assert b"Dashboard: Student (student)" in response.data
 
 
def test_login_wrong_password_is_rejected(client):
    # 1. Do: log in with a wrong password
    response = client.post(
        "/login",
        data={"email": "student@test.com", "password": "wrong-password"},
        follow_redirects=True,
    )
 
    # 2. Check: error message
    assert b"Invalid email or password" in response.data
 
 
def test_login_unknown_email_is_rejected(client):
    # 1. Do: log in with an email that does not exist
    response = client.post(
        "/login",
        data={"email": "nobody@test.com", "password": "student123"},
        follow_redirects=True,
    )
 
    # 2. Check: the same error message (does not reveal if the email exists)
    assert b"Invalid email or password" in response.data
 
 
def test_login_email_is_not_case_sensitive(client):
    # 1. Do: log in with the email in CAPITAL letters
    response = client.post(
        "/login",
        data={"email": "STUDENT@TEST.COM", "password": "student123"},
        follow_redirects=True,
    )
 
    # 2. Check: login still works
    assert b"Dashboard: Student (student)" in response.data
 
 
# ---------- Logout ----------
 
def test_logout_ends_the_session(client):
    # 1. Do: log in, then log out
    client.post("/login", data={"email": "student@test.com", "password": "student123"})
    response = client.get("/logout", follow_redirects=True)
 
    # 2. Check: "logged out" message
    assert b"logged out" in response.data
 
    # 3. Do: try to open the dashboard again
    response = client.get("/dashboard")
 
    # 4. Check: sent to the login page (302), so the session really ended
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
 
 
# ---------- Access control (decorators) ----------
 
def test_dashboard_requires_login(client):
    # 1. Do: open the dashboard without logging in
    response = client.get("/dashboard")
 
    # 2. Check: sent to the login page (302)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
 
 
def test_student_gets_403_on_admin_page(student_client):
    # 1. Do: a student opens an admin page
    response = student_client.get("/admin/courses")
 
    # 2. Check: access denied (403)
    assert response.status_code == 403
    assert b"Access denied" in response.data
 
 
def test_admin_can_open_admin_page(admin_client):
    # 1. Do: an admin opens an admin page
    response = admin_client.get("/admin/courses")
 
    # 2. Check: the page opens (200)
    assert response.status_code == 200
 
 
# ---------- Error handling ----------
 
def test_unknown_page_shows_custom_404(client):
    # 1. Do: open a page that does not exist
    response = client.get("/this-page-does-not-exist")
 
    # 2. Check: our own 404 page is shown
    assert response.status_code == 404
    assert b"Page not found" in response.data


# ---------- Validation and exception handling (BUG-001) ----------

def test_login_with_empty_fields_is_rejected(client):
    response = client.post(
        "/login", data={"email": "", "password": ""}, follow_redirects=True
    )

    assert b"Email and password are required" in response.data


def test_login_with_missing_fields_does_not_crash(client):
    response = client.post("/login", data={}, follow_redirects=True)

    assert response.status_code == 200
    assert b"Email and password are required" in response.data


def test_login_shows_database_error_message(client, monkeypatch):
    auth_module = sys.modules[client.application.view_functions["auth.login"].__module__]

    def broken_db():
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(auth_module, "get_db", broken_db)

    response = client.post(
        "/login",
        data={"email": "student@test.com", "password": "student123"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Something went wrong" in response.data
