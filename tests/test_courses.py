from database import get_db


def add_course(client, code="CS101", name="Intro to Programming",
               department_id=1, level="BS", fee="25000", capacity="40"):
    return client.post("/admin/courses/add", data={
        "course_code": code,
        "course_name": name,
        "department_id": department_id,
        "level": level,
        "fee": fee,
        "capacity": capacity,
    }, follow_redirects=True)


def query(sql, params=()):
    conn = get_db()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows


def enroll_student(course_id, times=1, status="active"):
    """Insert test enrollments directly (Module 3 does not exist yet)."""
    conn = get_db()
    for _ in range(times):
        conn.execute(
            "INSERT INTO enrollments (student_id, course_id, status) "
            "VALUES (2, ?, ?)",
            (course_id, status),
        )
    conn.commit()
    conn.close()


# ---------- Access control ----------

def test_anonymous_redirected_to_login(client):
    response = client.get("/admin/courses")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_student_cannot_open_admin_pages(student_client):
    for url in ("/admin/courses", "/admin/courses/add", "/admin/dashboard"):
        assert student_client.get(url).status_code == 403


# ---------- Add course ----------

def test_admin_can_add_course(admin_client):
    response = add_course(admin_client)
    assert b"Course added successfully" in response.data
    assert b"CS101" in response.data
    assert len(query("SELECT * FROM courses")) == 1


def test_course_code_is_saved_in_uppercase(admin_client):
    add_course(admin_client, code="cs102")
    rows = query("SELECT course_code FROM courses")
    assert rows[0]["course_code"] == "CS102"


def test_duplicate_course_code_is_rejected(admin_client):
    add_course(admin_client, code="CS101")
    response = add_course(admin_client, code="CS101", name="Another")
    assert b"already exists" in response.data
    assert len(query("SELECT * FROM courses")) == 1


def test_invalid_fee_and_capacity_rejected(admin_client):
    add_course(admin_client, code="X1", fee="-5")
    add_course(admin_client, code="X2", capacity="0")
    assert len(query("SELECT * FROM courses")) == 0


def test_invalid_level_rejected(admin_client):
    add_course(admin_client, code="X3", level="Diploma")
    assert len(query("SELECT * FROM courses")) == 0


# ---------- Update course ----------

def test_update_fee_and_capacity(admin_client):
    add_course(admin_client, fee="25000", capacity="40")
    response = admin_client.post(
        "/admin/courses/1/edit",
        data={"fee": "30000", "capacity": "45"},
        follow_redirects=True,
    )
    assert b"Course updated successfully" in response.data
    course = query("SELECT fee, capacity FROM courses WHERE id = 1")[0]
    assert course["fee"] == 30000
    assert course["capacity"] == 45


def test_capacity_cannot_go_below_enrolled(admin_client):
    add_course(admin_client, capacity="40")
    enroll_student(course_id=1, times=3)
    response = admin_client.post(
        "/admin/courses/1/edit",
        data={"fee": "25000", "capacity": "2"},
        follow_redirects=True,
    )
    assert b"cannot be less than" in response.data
    assert query("SELECT capacity FROM courses WHERE id = 1")[0]["capacity"] == 40


def test_capacity_equal_to_enrolled_is_allowed(admin_client):
    add_course(admin_client, capacity="40")
    enroll_student(course_id=1, times=3)
    admin_client.post(
        "/admin/courses/1/edit",
        data={"fee": "25000", "capacity": "3"},
        follow_redirects=True,
    )
    assert query("SELECT capacity FROM courses WHERE id = 1")[0]["capacity"] == 3


# ---------- Soft delete ----------

def test_soft_delete_keeps_row_and_enrollments(admin_client):
    add_course(admin_client)
    enroll_student(course_id=1, times=2)

    response = admin_client.post("/admin/courses/1/delete", follow_redirects=True)
    assert b"has been removed" in response.data

    course = query("SELECT is_active FROM courses WHERE id = 1")
    assert len(course) == 1                      # row still exists
    assert course[0]["is_active"] == 0           # only marked inactive
    assert len(query("SELECT * FROM enrollments")) == 2   # history safe


def test_deleted_course_not_in_list(admin_client):
    add_course(admin_client, code="GONE1")
    admin_client.post("/admin/courses/1/delete", follow_redirects=True)
    response = admin_client.get("/admin/courses")
    assert b"GONE1" not in response.data


def test_delete_requires_post(admin_client):
    add_course(admin_client)
    assert admin_client.get("/admin/courses/1/delete").status_code == 405


def test_deleted_course_cannot_be_edited(admin_client):
    add_course(admin_client)
    admin_client.post("/admin/courses/1/delete")
    response = admin_client.get("/admin/courses/1/edit", follow_redirects=True)
    assert b"Course not found" in response.data


# ---------- Dashboard ----------

def test_dashboard_counts(admin_client):
    add_course(admin_client, code="A1")
    add_course(admin_client, code="A2")
    add_course(admin_client, code="A3")
    admin_client.post("/admin/courses/3/delete")   # A3 becomes inactive

    enroll_student(course_id=1)
    enroll_student(course_id=2)    # same student, 2 courses -> counts as 1

    response = admin_client.get("/admin/dashboard")
    assert b'<div class="stat-number">2</div>' in response.data  # active courses
    assert b'<div class="stat-number">1</div>' in response.data  # distinct students
    assert b'<div class="stat-number">2</div>' in response.data  # users (admin + student)


def test_dropped_enrollments_not_counted(admin_client):
    add_course(admin_client)
    enroll_student(course_id=1, status="dropped")
    response = admin_client.get("/admin/courses")
    assert b"0 / 40" in response.data

def test_nan_and_infinite_fee_rejected(admin_client):
    """Fee must be a real, finite number (bug: nan and inf were accepted)."""
    for bad_fee in ("nan", "inf"):
        response = add_course(admin_client, code=f"BAD-{bad_fee}", fee=bad_fee)
        assert b"Fee must be zero or more" in response.data
    assert len(query("SELECT * FROM courses")) == 0
