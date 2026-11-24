"""Tests for the root page (/)."""


def test_home_shows_project_name(client):
    """The root page shows the project name."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"Student Enrollment Management System" in response.data


def test_home_has_login_and_signup_links(client):
    """A logged-out visitor can reach Login and Sign up from the root page."""
    response = client.get("/")
    assert b'href="/login"' in response.data
    assert b'href="/signup"' in response.data


def test_home_no_longer_shows_placeholder_text(client):
    """The old 'Flask is running!' text is gone."""
    response = client.get("/")
    assert b"Flask is running" not in response.data


def test_home_sends_logged_in_user_to_dashboard(client):
    """A user who is already logged in goes straight to the dashboard."""
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["name"] = "Test User"
        sess["role"] = "student"
    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
