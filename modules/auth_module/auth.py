from flask import Blueprint, render_template, request

auth_bp = Blueprint("auth", __name__, template_folder="templates")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if password != confirm_password:
            return "Passwords do not match."

        return f"Received: {name}, {email}"

    return render_template("auth/signup.html")