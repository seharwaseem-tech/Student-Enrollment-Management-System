"""Module 3: student routes (course catalog, enroll, My Courses and drop)."""

import sqlite3
from contextlib import closing

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

import database
from modules.auth_module.decorators import student_required

student_bp = Blueprint(
    "student",
    __name__,
    url_prefix="/student",
    template_folder="templates",
)

LEVELS = ("BS", "MS", "PhD")
DB_ERROR = "Something went wrong. Please try again."


def get_connection():
    """Open the database and return rows that can be read by column name."""
    conn = sqlite3.connect(database.DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def check_enrollment_rules(conn, student_id, course):
    """Return an error message if the student cannot enroll, otherwise None."""
    if course is None or not course["is_active"]:
        return "This course is not available."

    already = conn.execute(
        "SELECT id FROM enrollments WHERE student_id = ? AND course_id = ? AND status = 'active'",
        (student_id, course["id"]),
    ).fetchone()
    if already:
        return "You are already enrolled in this course."

    taken = conn.execute(
        "SELECT COUNT(*) FROM enrollments WHERE course_id = ? AND status = 'active'",
        (course["id"],),
    ).fetchone()[0]
    if taken >= course["capacity"]:
        return "Sorry, this course is full."

    return None


@student_bp.route("/courses")
@student_required
def catalog():
    """Show active courses with seats left. Filters: ?department_id=1 and ?level=MS"""
    department_id = request.args.get("department_id", type=int)
    level = request.args.get("level", "")
    student_id = session["user_id"]

    sql = """
        SELECT c.id, c.course_code, c.course_name, c.level, c.fee,
               d.name AS department_name,
               c.capacity - COUNT(e.id) AS seats_left,
               EXISTS (
                   SELECT 1 FROM enrollments x
                   WHERE x.course_id = c.id AND x.student_id = ? AND x.status = 'active'
               ) AS is_enrolled
        FROM courses c
        JOIN departments d ON d.id = c.department_id
        LEFT JOIN enrollments e ON e.course_id = c.id AND e.status = 'active'
        WHERE c.is_active = 1
    """
    params = [student_id]
    if department_id:
        sql += " AND c.department_id = ?"
        params.append(department_id)
    if level in LEVELS:
        sql += " AND c.level = ?"
        params.append(level)
    sql += " GROUP BY c.id ORDER BY c.course_code"

    try:
        with closing(get_connection()) as conn:
            courses = conn.execute(sql, params).fetchall()
            departments = conn.execute(
                "SELECT id, name FROM departments ORDER BY name"
            ).fetchall()
    except sqlite3.Error:
        flash(DB_ERROR, "error")
        courses, departments = [], []

    return render_template(
        "student/catalog.html",
        courses=courses,
        departments=departments,
        selected_department=department_id,
        levels=LEVELS,
        selected_level=level,
    )


@student_bp.route("/enroll/<int:course_id>/confirm")
@student_required
def confirm_enroll(course_id):
    """Ask the student 'Are you sure?' before enrolling (nothing is saved here)."""
    student_id = session["user_id"]
    try:
        with closing(get_connection()) as conn:
            course = conn.execute(
                "SELECT id, course_code, course_name, fee, capacity, is_active "
                "FROM courses WHERE id = ?",
                (course_id,),
            ).fetchone()
            message = check_enrollment_rules(conn, student_id, course)
    except sqlite3.Error:
        message = DB_ERROR

    if message:
        flash(message, "error")
        return redirect(url_for("student.catalog"))

    return render_template("student/confirm_enroll.html", course=course)


@student_bp.route("/enroll/<int:course_id>", methods=["POST"])
@student_required
def enroll(course_id):
    """Enroll the logged-in student in a course (the 3 rules are checked first)."""
    student_id = session["user_id"]
    try:
        with closing(get_connection()) as conn:
            conn.execute("BEGIN IMMEDIATE")  # lock first: check and insert stay together
            course = conn.execute(
                "SELECT id, capacity, is_active FROM courses WHERE id = ?", (course_id,)
            ).fetchone()
            message = check_enrollment_rules(conn, student_id, course)
            if not message:
                conn.execute(
                    "INSERT INTO enrollments (student_id, course_id, status) "
                    "VALUES (?, ?, 'active')",
                    (student_id, course_id),
                )
                conn.commit()
    except sqlite3.Error:
        message = DB_ERROR

    if message:
        flash(message, "error")
    else:
        flash("Enrolled successfully.", "success")
    return redirect(url_for("student.catalog"))


@student_bp.route("/my-courses")
@student_required
def my_courses():
    """List the courses the logged-in student is enrolled in."""
    student_id = session["user_id"]
    try:
        with closing(get_connection()) as conn:
            courses = conn.execute(
                """
                SELECT e.id AS enrollment_id, e.enrolled_at,
                       c.course_code, c.course_name, c.level, c.fee,
                       d.name AS department_name
                FROM enrollments e
                JOIN courses c ON c.id = e.course_id
                JOIN departments d ON d.id = c.department_id
                WHERE e.student_id = ? AND e.status = 'active'
                ORDER BY c.course_code
                """,
                (student_id,),
            ).fetchall()
    except sqlite3.Error:
        flash(DB_ERROR, "error")
        courses = []
    return render_template("student/my_courses.html", courses=courses)


@student_bp.route("/drop/<int:enrollment_id>/confirm")
@student_required
def confirm_drop(enrollment_id):
    """Ask the student 'Are you sure?' before dropping a course."""
    student_id = session["user_id"]
    try:
        with closing(get_connection()) as conn:
            course = conn.execute(
                """
                SELECT e.id AS enrollment_id, c.course_code, c.course_name
                FROM enrollments e
                JOIN courses c ON c.id = e.course_id
                WHERE e.id = ? AND e.student_id = ? AND e.status = 'active'
                """,
                (enrollment_id, student_id),
            ).fetchone()
    except sqlite3.Error:
        flash(DB_ERROR, "error")
        return redirect(url_for("student.my_courses"))

    if course is None:
        flash("Enrollment not found.", "error")
        return redirect(url_for("student.my_courses"))

    return render_template("student/confirm_drop.html", course=course)


@student_bp.route("/drop/<int:enrollment_id>", methods=["POST"])
@student_required
def drop(enrollment_id):
    """Drop one of the student's own active enrollments (the record is kept)."""
    student_id = session["user_id"]
    try:
        with closing(get_connection()) as conn:
            enrollment = conn.execute(
                "SELECT id FROM enrollments WHERE id = ? AND student_id = ? AND status = 'active'",
                (enrollment_id, student_id),
            ).fetchone()
            if enrollment is not None:
                conn.execute(
                    "UPDATE enrollments SET status = 'dropped' WHERE id = ?", (enrollment_id,)
                )
                conn.commit()
    except sqlite3.Error:
        flash(DB_ERROR, "error")
        return redirect(url_for("student.my_courses"))

    if enrollment is None:
        flash("Enrollment not found.", "error")
    else:
        flash("Course dropped successfully.", "success")
    return redirect(url_for("student.my_courses"))
