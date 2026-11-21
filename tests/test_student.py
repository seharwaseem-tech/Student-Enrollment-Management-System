"""
Module 3 (Student: course catalog and enrollment) tests.

Every test has the same 2 steps:
    1. DO something   (open a page or send a form)
    2. CHECK the result with assert
"""


def test_catalog_opens_for_student(student_client):
    # 1. Do: a student opens the course catalog
    response = student_client.get("/student/courses")

    # 2. Check: the page opens (200)
    assert response.status_code == 200
    assert b"Course Catalog" in response.data


def test_admin_cannot_open_student_catalog(admin_client):
    # 1. Do: an admin opens the student catalog
    response = admin_client.get("/student/courses")

    # 2. Check: access denied (403)
    assert response.status_code == 403


def test_logged_out_user_is_sent_to_login(client):
    # 1. Do: open the catalog without logging in
    response = client.get("/student/courses")

    # 2. Check: sent to the login page (302)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]