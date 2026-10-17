from flask import Blueprint

from modules.auth_module.decorators import admin_required

course_bp = Blueprint(
    "courses",
    __name__,
    url_prefix="/admin",
    template_folder="templates",
)


@course_bp.route("/ping")
@admin_required
def ping():
    """Temporary route to confirm the blueprint works. Removed in Step 4."""
    return "Course module is working."