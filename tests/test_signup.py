"""
Module 1: Signup tests (form, saving, validation).
 
Every test has the same 2 steps:
    1. DO something   (open a page or send a form)
    2. CHECK the result with assert
 
Test accounts (created by conftest.py):
    student@test.com / student123
    admin@test.com   / admin123
"""
import database
 
 
# ---------- Signup ----------
 
def test_signup_page_opens(client):
    # 1. Do: open the signup page
    response = client.get("/signup")
 
    # 2. Check: page opens (200) and shows "Sign Up"
    assert response.status_code == 200
    assert b"Sign Up" in response.data
 
 
def test_signup_creates_student_account(client):
    # 1. Do: fill the signup form with valid data
    response = client.post(
        "/signup",
        data={
            "name": "New Student",
            "email": "new@test.com",
            "password": "secret123",
            "confirm_password": "secret123",
        },
        follow_redirects=True,
    )
 
    # 2. Check: success message, and the user is saved with role "student"
    assert b"Account created successfully" in response.data
 
    conn = database.get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", ("new@test.com",)).fetchone()
    conn.close()
    assert user is not None
    assert user["role"] == "student"
 
 
def test_password_is_stored_hashed(client):
    # 1. Do: sign up with password "secret123"
    client.post(
        "/signup",
        data={
            "name": "New Student",
            "email": "new@test.com",
            "password": "secret123",
            "confirm_password": "secret123",
        },
    )
 
    # 2. Check: the saved password is NOT the plain text
    conn = database.get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", ("new@test.com",)).fetchone()
    conn.close()
    assert user["password"] != "secret123"
 
 
def test_signup_duplicate_email_is_rejected(client):
    # 1. Do: sign up with an email that already exists
    response = client.post(
        "/signup",
        data={
            "name": "New Student",
            "email": "student@test.com",
            "password": "secret123",
            "confirm_password": "secret123",
        },
        follow_redirects=True,
    )
 
    # 2. Check: "already registered" message
    assert b"already registered" in response.data
 
 
def test_signup_password_mismatch_is_rejected(client):
    # 1. Do: sign up with two different passwords
    response = client.post(
        "/signup",
        data={
            "name": "New Student",
            "email": "new@test.com",
            "password": "secret123",
            "confirm_password": "different123",
        },
        follow_redirects=True,
    )
 
    # 2. Check: error message, and the user was not saved
    assert b"Passwords do not match" in response.data
 
    conn = database.get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", ("new@test.com",)).fetchone()
    conn.close()
    assert user is None
 
 
# ---------- Server-side validation ----------
 
def test_signup_rejects_blank_name(client):
    # 1. Do: sign up with a name that is only spaces
    client.post(
        "/signup",
        data={
            "name": "   ",
            "email": "new@test.com",
            "password": "secret123",
            "confirm_password": "secret123",
        },
    )
 
    # 2. Check: the user was not saved
    conn = database.get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", ("new@test.com",)).fetchone()
    conn.close()
    assert user is None
 
 
def test_signup_rejects_short_password(client):
    # 1. Do: sign up with a password that is too short
    client.post(
        "/signup",
        data={
            "name": "New Student",
            "email": "new@test.com",
            "password": "123",
            "confirm_password": "123",
        },
    )
 
    # 2. Check: the user was not saved
    conn = database.get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", ("new@test.com",)).fetchone()
    conn.close()
    assert user is None
 
 
def test_signup_rejects_invalid_email(client):
    # 1. Do: sign up with an invalid email
    client.post(
        "/signup",
        data={
            "name": "New Student",
            "email": "not-an-email",
            "password": "secret123",
            "confirm_password": "secret123",
        },
    )
 
    # 2. Check: the user was not saved
    conn = database.get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", ("not-an-email",)).fetchone()
    conn.close()
    assert user is None
 