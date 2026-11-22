"""Tests for the dashboard page every user sees after login."""


def test_student_dashboard_has_links(student_client):
    response = student_client.get("/dashboard")

    assert b"Dashboard:" in response.data
    assert b"/student/courses" in response.data
    assert b"/student/my-courses" in response.data


def test_admin_dashboard_has_link_to_courses(admin_client):
    response = admin_client.get("/dashboard")

    assert b"Dashboard:" in response.data
    assert b"/admin/courses" in response.data


def test_dashboard_has_navbar_with_logout(student_client):
    response = student_client.get("/dashboard")

    assert b"Logout" in response.data