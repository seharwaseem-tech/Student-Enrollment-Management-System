import sqlite3

from flask import Blueprint, render_template, request

import database
from modules.auth_module.decorators import student_required

student_bp = Blueprint(
    "student",
    __name__,
    url_prefix="/student",
    template_folder="templates",
)


def get_connection():
    conn = sqlite3.connect(database.DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


@student_bp.route("/courses")
@student_required
def catalog():
    """Show active courses with seats left. Optional filter: ?department_id=1"""
    department_id = request.args.get("department_id", type=int)

    sql = """
        SELECT c.id, c.course_code, c.course_name, c.level, c.fee,
               d.name AS department_name,
               c.capacity - COUNT(e.id) AS seats_left
        FROM courses c
        JOIN departments d ON d.id = c.department_id
        LEFT JOIN enrollments e ON e.course_id = c.id AND e.status = 'active'
        WHERE c.is_active = 1
    """
    params = []
    if department_id:
        sql += " AND c.department_id = ?"
        params.append(department_id)
    sql += " GROUP BY c.id ORDER BY c.course_code"

    conn = get_connection()
    courses = conn.execute(sql, params).fetchall()
    departments = conn.execute("SELECT id, name FROM departments ORDER BY name").fetchall()
    conn.close()

    return render_template(
        "student/catalog.html",
        courses=courses,
        departments=departments,
        selected_department=department_id,
    )