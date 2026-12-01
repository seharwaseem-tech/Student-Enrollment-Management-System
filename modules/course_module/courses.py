"""Admin course management: list, add, edit, soft delete and dashboard."""

import math
import sqlite3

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
    if level in ("BS", "MS", "PhD"):
        query += " AND c.level = ?"
        params.append(level)

    query += " GROUP BY c.id ORDER BY d.name, c.level, c.course_code"

    conn = get_db()
    courses = conn.execute(query, params).fetchall()
    departments = conn.execute(
        "SELECT id, name FROM departments ORDER BY name"
    ).fetchall()
    conn.close()

    return render_template(
        "courses/list.html",
        courses=courses,
        departments=departments,
        selected_department=department_id,
        selected_level=level,
    )


@course_bp.route("/courses/add", methods=["GET", "POST"])
@admin_required
def add_course():
    """Show the add-course form and save a new course."""
    conn = get_db()
    departments = conn.execute(
        "SELECT id, name FROM departments ORDER BY name"
    ).fetchall()

    if request.method == "POST":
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

        error = None
        if not course_code or not course_name:
            error = "Course code and name are required."
        elif not department_id:
            error = "Please select a department."
        elif level not in ("BS", "MS", "PhD"):
            error = "Please select a valid level."
        elif fee is None or not math.isfinite(fee) or fee < 0:
            error = "Fee must be zero or more."
        elif capacity is None or capacity <= 0:
            error = "Capacity must be at least 1."

        if error:
            conn.close()
            flash(error, "error")
            return render_template(
                "courses/add.html", departments=departments, form=form
            )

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
            return render_template(
                "courses/add.html", departments=departments, form=form
            )
        finally:
            conn.close()

        flash("Course added successfully.", "success")
        return redirect(url_for("courses.course_list"))

    conn.close()
    return render_template("courses/add.html", departments=departments, form={})


@course_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_course(course_id):
    """Update fee and capacity of an active course."""
    conn = get_db()
    if request.method == "POST":
        conn.execute("BEGIN IMMEDIATE")

    course = conn.execute("""
        SELECT c.id, c.course_code, c.course_name, c.level,
               c.fee, c.capacity,
               d.name AS department,
               (SELECT COUNT(*) FROM enrollments e
                WHERE e.course_id = c.id AND e.status = 'active') AS enrolled
        FROM courses c
        JOIN departments d ON d.id = c.department_id
        WHERE c.id = ? AND c.is_active = 1
    """, (course_id,)).fetchone()

    if course is None:
        if request.method == "POST":
            conn.rollback()
        conn.close()
        flash("Course not found.", "error")
        return redirect(url_for("courses.course_list"))

    if request.method == "POST":
        fee = request.form.get("fee", type=float)
        capacity = request.form.get("capacity", type=int)

        error = None
        if fee is None or not math.isfinite(fee) or fee < 0:
            error = "Fee must be zero or more."
        elif capacity is None or capacity <= 0:
            error = "Capacity must be at least 1."
        elif capacity < course["enrolled"]:
            error = (
                f"Capacity cannot be less than the {course['enrolled']} "
                "students already enrolled."
            )

        if error:
            conn.rollback()
            conn.close()
            flash(error, "error")
            return render_template("courses/edit.html", course=course)

        conn.execute(
            "UPDATE courses SET fee = ?, capacity = ? WHERE id = ?",
            (fee, capacity, course_id),
        )
        conn.commit()
        conn.close()

        flash("Course updated successfully.", "success")
        return redirect(url_for("courses.course_list"))

    conn.close()
    return render_template("courses/edit.html", course=course)


@course_bp.route("/courses/<int:course_id>/delete", methods=["POST"])
@admin_required
def delete_course(course_id):
    """Soft delete: mark the course inactive instead of removing it."""
    conn = get_db()
    course = conn.execute(
        "SELECT course_code FROM courses WHERE id = ? AND is_active = 1",
        (course_id,),
    ).fetchone()

    if course is None:
        conn.close()
        flash("Course not found.", "error")
        return redirect(url_for("courses.course_list"))

    conn.execute("UPDATE courses SET is_active = 0 WHERE id = ?", (course_id,))
    conn.commit()
    conn.close()

    flash(f"Course {course['course_code']} has been removed.", "success")
    return redirect(url_for("courses.course_list"))


@course_bp.route("/dashboard")
@admin_required
def dashboard():
    """Summary statistics for the admin."""
    conn = get_db()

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

    conn.close()

    return render_template(
        "courses/dashboard.html",
        total_courses=total_courses,
        total_enrolled_students=total_enrolled_students,
        total_users=total_users,
    )
