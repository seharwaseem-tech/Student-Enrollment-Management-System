from flask import Blueprint

auth_bp = Blueprint("auth", __name__, template_folder="templates")


@auth_bp.route("/signup")
def signup():
    return "Signup page"