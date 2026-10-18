from flask import Blueprint, render_template, request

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