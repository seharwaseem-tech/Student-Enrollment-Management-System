"""Admin course management: list, add, edit, soft delete and dashboard."""

import math
import sqlite3
from contextlib import closing

from flask import (
    Blueprint, flash, redirect, render_template, request, url_for
)

from database import get_db
from modules.auth_module.decorators import admin_required

course_bp = Blueprint(
    "courses",
    __name__,
    url_prefix="/admin",
    template_folder="templates",
)

LEVELS = ("BS", "MS", "PhD")
DB_ERROR = "Something went wrong. Please try again."

DEPARTMENTS_SQL = "SELECT id, name FROM departments ORDER BY name"

COURSE_SQL = """
    SELECT c.id, c.course_code, c.course_name, c.level,
           c.fee, c.capacity,
           d.name AS department,
           (SELECT COUNT(*) FROM enrollments e
            WHERE e.course_id = c.id AND e.status = 'active') AS enrolled
    FROM courses c
    JOIN departments d ON d.id = c.department_id
    WHERE c.id = ? AND c.is_active = 1
"""


def check_fee_and_capacity(fee, capacity):
    """Return an error message if the fee or capacity is not valid, otherwise None."""
    if fee is None or not math.isfinite(fee) or fee < 0:
        return "Fee must be zero or more."
    if capacity is None or capacity <= 0:
        return "Capacity must be at least 1."
    return None


@course_bp.route("/courses")
@admin_required
def course_list():
    """Show active courses with department, level and enrolled count."""
    department_id = request.args.get("department_id", type=int)
    level = request.args.get("level", "")

    query = """
        SELECT c.id, c.course_code, c.course_name, c.level,
               c.fee, c.capacity,
               d.name AS department,
               COUNT(e.id) AS enrolled
        FROM courses c
        JOIN departments d ON d.id = c.department_id
        LEFT JOIN enrollments e
               ON e.course_id = c.id AND e.status = 'active'
        WHERE c.is_active = 1
    """
    params = []

    if department_id:
        query += " AND c.department_id = ?"
        params.append(department_id)
    if level in LEVELS:
        query += " AND c.level = ?"
        params.append(level)

    query += " GROUP BY c.id ORDER BY d.name, c.level, c.course_code"

    try:
        with closing(get_db()) as conn:
            courses = conn.execute(query, params).fetchall()
            departments = conn.execute(DEPARTMENTS_SQL).fetchall()
    except sqlite3.Error:
        flash(DB_ERROR, "error")
        courses, departments = [], []

    return render_template(
        "courses/list.html",
        courses=courses,
        departments=departments,
        selected_department=department_id,
        selected_level=level,
    )


def save_new_course(conn, departments):
    """Check the posted add-course form and save the course. Returns the response."""
    course_code = request.form.get("course_code", "").strip().upper()
    course_name = request.form.get("course_name", "").strip()
    department_id = request.form.get("department_id", type=int)
    level = request.form.get("level", "")
    fee = request.form.get("fee", type=float)
    capacity = request.form.get("capacity", type=int)

    # Keep what the admin typed, so the form is refilled on error
    form = {
        "course_code": course_code,
        "course_name": course_name,
        "department_id": department_id,
        "level": level,
        "fee": request.form.get("fee", ""),
        "capacity": request.form.get("capacity", ""),
    }

    department_ids = [department["id"] for department in departments]
    if not course_code or not course_name:
        error = "Course code and name are required."
    elif department_id not in department_ids:
        error = "Please select a department."
    elif level not in LEVELS:
        error = "Please select a valid level."
    else:
        error = check_fee_and_capacity(fee, capacity)

    if error:
        flash(error, "error")
        return render_template("courses/add.html", departments=departments, form=form)

    try:
        conn.execute(
            "INSERT INTO courses "
            "(course_code, course_name, department_id, level, fee, capacity) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (course_code, course_name, department_id, level, fee, capacity),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        flash(f"Course code '{course_code}' already exists.", "error")
        return render_template("courses/add.html", departments=departments, form=form)

    flash("Course added successfully.", "success")
    return redirect(url_for("courses.course_list"))


@course_bp.route("/courses/add", methods=["GET", "POST"])
@admin_required
def add_course():
    """Show the add-course form and save a new course."""
    departments = []
    try:
        with closing(get_db()) as conn:
            departments = conn.execute(DEPARTMENTS_SQL).fetchall()
            if request.method == "POST":
                return save_new_course(conn, departments)
    except sqlite3.Error:
        flash(DB_ERROR, "error")
    return render_template("courses/add.html", departments=departments, form={})


def update_course(conn, course):
    """Check the posted fee and capacity and save them. Returns the response."""
    fee = request.form.get("fee", type=float)
    capacity = request.form.get("capacity", type=int)

    error = check_fee_and_capacity(fee, capacity)
    if error is None and capacity < course["enrolled"]:
        error = (
            f"Capacity cannot be less than the {course['enrolled']} "
            "students already enrolled."
        )

    if error:
        flash(error, "error")
        return render_template("courses/edit.html", course=course)

    conn.execute(
        "UPDATE courses SET fee = ?, capacity = ? WHERE id = ?",
        (fee, capacity, course["id"]),
    )
    conn.commit()
    flash("Course updated successfully.", "success")
    return redirect(url_for("courses.course_list"))


@course_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_course(course_id):
    """Update fee and capacity of an active course."""
    try:
        with closing(get_db()) as conn:
            if request.method == "POST":
                # Lock first, so a student cannot enroll between the enrolled
                # count and the UPDATE (the two steps stay together).
                conn.execute("BEGIN IMMEDIATE")
            course = conn.execute(COURSE_SQL, (course_id,)).fetchone()
            if course is None:
                flash("Course not found.", "error")
                return redirect(url_for("courses.course_list"))
            if request.method == "POST":
                return update_course(conn, course)
    except sqlite3.Error:
        flash(DB_ERROR, "error")
        return redirect(url_for("courses.course_list"))
    return render_template("courses/edit.html", course=course)


@course_bp.route("/courses/<int:course_id>/delete", methods=["POST"])
@admin_required
def delete_course(course_id):
    """Soft delete: mark the course inactive instead of removing it."""
    try:
        with closing(get_db()) as conn:
            course = conn.execute(
                "SELECT course_code FROM courses WHERE id = ? AND is_active = 1",
                (course_id,),
            ).fetchone()
            if course is not None:
                conn.execute("UPDATE courses SET is_active = 0 WHERE id = ?", (course_id,))
                conn.commit()
    except sqlite3.Error:
        flash(DB_ERROR, "error")
        return redirect(url_for("courses.course_list"))

    if course is None:
        flash("Course not found.", "error")
    else:
        flash(f"Course {course['course_code']} has been removed.", "success")
    return redirect(url_for("courses.course_list"))


@course_bp.route("/dashboard")
@admin_required
def dashboard():
    """Summary statistics for the admin."""
    try:
        with closing(get_db()) as conn:
            total_courses = conn.execute(
                "SELECT COUNT(*) AS n FROM courses WHERE is_active = 1"
            ).fetchone()["n"]

            # DISTINCT: a student enrolled in 3 courses is still 1 student
            total_enrolled_students = conn.execute("""
                SELECT COUNT(DISTINCT e.student_id) AS n
                FROM enrollments e
                JOIN courses c ON c.id = e.course_id
                WHERE e.status = 'active' AND c.is_active = 1
            """).fetchone()["n"]

            total_users = conn.execute(
                "SELECT COUNT(*) AS n FROM users"
            ).fetchone()["n"]
    except sqlite3.Error:
        flash(DB_ERROR, "error")
        total_courses = total_enrolled_students = total_users = 0

    return render_template(
        "courses/dashboard.html",
        total_courses=total_courses,
        total_enrolled_students=total_enrolled_students,
        total_users=total_users,
    )
