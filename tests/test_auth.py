import database


def signup(client, name="New Student", email="new@test.com",
           password="secret123", confirm="secret123"):
    """Helper: submit the signup form and follow the redirect."""
    return client.post(
        "/signup",
        data={
            "name": name,
            "email": email,
            "password": password,
            "confirm_password": confirm,
        },
        follow_redirects=True,
    )


def get_user(email):
    """Helper: read one user row straight from the test database."""
    conn = database.get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return user


# ---------- Signup ----------

def test_signup_page_opens(client):
    response = client.get("/signup")
    assert response.status_code == 200
    assert b"Sign Up" in response.data


def test_signup_creates_student_account(client):
    response = signup(client)
    assert b"Account created successfully" in response.data
    user = get_user("new@test.com")
    assert user is not None
    assert user["role"] == "student"


def test_password_is_stored_hashed(client):
    signup(client)
    user = get_user("new@test.com")
    assert user["password"] != "secret123"


def test_signup_duplicate_email_is_rejected(client):
    response = signup(client, email="student@test.com")
    assert b"already registered" in response.data


def test_signup_password_mismatch_is_rejected(client):
    response = signup(client, confirm="different123")
    assert b"Passwords do not match" in response.data
    assert get_user("new@test.com") is None




# ---------- Login ----------

def login(client, email, password):
    """Helper: submit the login form and follow the redirect."""
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_login_success_shows_dashboard(client):
    response = login(client, "student@test.com", "student123")
    assert b"Dashboard: Student (student)" in response.data


def test_login_wrong_password_is_rejected(client):
    response = login(client, "student@test.com", "wrong-password")
    assert b"Invalid email or password" in response.data


def test_login_unknown_email_is_rejected(client):
    response = login(client, "nobody@test.com", "student123")
    assert b"Invalid email or password" in response.data


def test_login_email_is_not_case_sensitive(client):
    response = login(client, "STUDENT@TEST.COM", "student123")
    assert b"Dashboard: Student (student)" in response.data


# ---------- Logout ----------

def test_logout_ends_the_session(client):
    login(client, "student@test.com", "student123")
    response = client.get("/logout", follow_redirects=True)
    assert b"logged out" in response.data

    # After logout the dashboard must be protected again
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


# ---------- Access control (decorators) ----------

def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_student_gets_403_on_admin_page(student_client):
    response = student_client.get("/admin/courses")
    assert response.status_code == 403
    assert b"Access denied" in response.data


def test_admin_can_open_admin_page(admin_client):
    response = admin_client.get("/admin/courses")
    assert response.status_code == 200




# ---------- Server-side validation ----------

def test_signup_rejects_blank_name(client):
    signup(client, name="   ")
    assert get_user("new@test.com") is None


def test_signup_rejects_short_password(client):
    signup(client, password="123", confirm="123")
    assert get_user("new@test.com") is None


def test_signup_rejects_invalid_email(client):
    signup(client, email="not-an-email")
    assert get_user("not-an-email") is None



# ---------- Error handling ----------

def test_unknown_page_shows_custom_404(client):
    response = client.get("/this-page-does-not-exist")
    assert response.status_code == 404
    assert b"Page not found" in response.data