from flask import Blueprint, render_template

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
    """Show all active courses with their enrolled student count."""
    conn = get_db()
    courses = conn.execute("""
        SELECT c.id, c.course_code, c.course_name, c.department,
               c.fee, c.capacity,
               COUNT(e.id) AS enrolled
        FROM courses c
        LEFT JOIN enrollments e
               ON e.course_id = c.id AND e.status = 'active'
        WHERE c.is_active = 1
        GROUP BY c.id
        ORDER BY c.course_code
    """).fetchall()
    conn.close()
    return render_template("courses/list.html", courses=courses)