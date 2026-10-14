from flask import Blueprint, render_template

auth_bp = Blueprint("auth", __name__, template_folder="templates")


@auth_bp.route("/signup")
def signup():
    return render_template("auth/signup.html")