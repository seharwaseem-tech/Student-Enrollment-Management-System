from flask import Blueprint, render_template

from modules.auth_module.decorators import student_required

student_bp = Blueprint(
    "student",
    __name__,
    url_prefix="/student",
    template_folder="templates",
)


@student_bp.route("/courses")
@student_required
def catalog():
    """Course catalog for students (the course list is added in Step 2)."""
    return render_template("student/catalog.html")