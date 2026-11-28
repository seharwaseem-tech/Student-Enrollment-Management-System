"""Module 4: student enrollment history (current and dropped courses)."""

from flask import Blueprint, render_template, session

from database import get_db
from modules.auth_module.decorators import student_required

history_bp = Blueprint(
    "history",
    __name__,
    url_prefix="/student",
    template_folder="templates",
)

# No "is_active" filter here on purpose: a course removed by the admin (soft delete)
# must stay visible in the history of the students who were enrolled in it.
HISTORY_SQL = """
    SELECT e.id AS enrollment_id, e.status, e.enrolled_at,
           c.course_code, c.course_name, c.level, c.fee, c.is_active,
           d.name AS department_name
    FROM enrollments e
    JOIN courses c ON c.id = e.course_id
    JOIN departments d ON d.id = c.department_id
    WHERE e.student_id = ?
    ORDER BY e.enrolled_at DESC, e.id DESC
"""


def get_student_history(conn, student_id):
    """Return (current, dropped): the enrollment records of one student, newest first.

    Each record is a dictionary. The extra key removed_by_admin is True when
    the admin has removed (soft deleted) the course.
    """
    current = []
    dropped = []
    for row in conn.execute(HISTORY_SQL, (student_id,)).fetchall():
        record = dict(row)
        record["removed_by_admin"] = not row["is_active"]
        if row["status"] == "active":
            current.append(record)
        else:
            dropped.append(record)
    return current, dropped


@history_bp.route("/history")
@student_required
def history():
    """Show the logged-in student's current courses and dropped courses."""
    conn = get_db()
    current, dropped = get_student_history(conn, session["user_id"])
    conn.close()
    return render_template("history/history.html", current=current, dropped=dropped)
