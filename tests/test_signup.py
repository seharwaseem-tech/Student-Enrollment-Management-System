"""
Module 1: Signup tests (form, saving, validation, password rules).

Every test has the same 2 steps:
    1. DO something   (open a page or send a form)
    2. CHECK the result with assert

Test accounts (created by conftest.py):
    student@test.com / student123
    admin@test.com   / admin123
"""
import sqlite3
import sys

import pytest

import database

STRONG = "Secret@123"


def signup(client, password=STRONG, confirm=None, name="New Student", email="new@test.com"):
    """Send the signup form. confirm defaults to the same value as password."""
    return client.post(
        "/signup",
        data={
            "name": name,
            "email": email,
            "password": password,
            "confirm_password": password if confirm is None else confirm,
        },
        follow_redirects=True,
    )


def user_in_db(email):
    """Return the saved user row (or None)."""
    conn = database.get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return user


# ---------- Signup ----------

def test_signup_page_opens(client):
    response = client.get("/signup")

    assert response.status_code == 200
    assert b"Sign Up" in response.data


def test_signup_page_shows_password_rules(client):
    response = client.get("/signup")

    assert b"1 capital letter" in response.data


def test_signup_creates_student_account(client):
    response = signup(client)

    assert b"Account created successfully" in response.data
    user = user_in_db("new@test.com")
    assert user is not None
    assert user["role"] == "student"


def test_password_is_stored_hashed(client):
    signup(client)

    assert user_in_db("new@test.com")["password"] != STRONG


def test_signup_duplicate_email_is_rejected(client):
    response = signup(client, email="student@test.com")

    assert b"already registered" in response.data


def test_signup_password_mismatch_is_rejected(client):
    response = signup(client, confirm="Different@123")

    assert b"Passwords do not match" in response.data
    assert user_in_db("new@test.com") is None


# ---------- Server-side validation ----------

def test_signup_rejects_blank_name(client):
    signup(client, name="   ")

    assert user_in_db("new@test.com") is None


def test_signup_rejects_too_long_name(client):
    response = signup(client, name="A" * 101)

    assert b"Name must be at most 100 characters" in response.data
    assert user_in_db("new@test.com") is None


def test_signup_rejects_invalid_email(client):
    signup(client, email="not-an-email")

    assert user_in_db("not-an-email") is None


# ---------- Password rules (BUG-001) ----------

@pytest.mark.parametrize(
    "password, message",
    [
        ("Ab1!", b"at least 8 characters"),
        ("secret@123", b"1 capital letter"),
        ("SECRET@123", b"1 small letter"),
        ("Secret@abc", b"1 number"),
        ("Secret1234", b"1 symbol"),
        ("Secret @123", b"must not contain spaces"),
        ("Aa1!" + "x" * 61, b"at most 64 characters"),
    ],
)
def test_signup_rejects_weak_password(client, password, message):
    response = signup(client, password=password)

    assert message in response.data
    assert user_in_db("new@test.com") is None


@pytest.mark.parametrize("password", ["Secret@123", "Abcdef1#", "Pa$$w0rd!", "Zz9_aaaa"])
def test_signup_accepts_strong_password(client, password):
    response = signup(client, password=password)

    assert b"Account created successfully" in response.data
    assert user_in_db("new@test.com") is not None


def test_signup_shows_database_error_message(client, monkeypatch):
    auth_module = sys.modules[client.application.view_functions["auth.signup"].__module__]

    def broken_db():
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(auth_module, "get_db", broken_db)

    response = signup(client)

    assert response.status_code == 200
    assert b"Something went wrong" in response.data
