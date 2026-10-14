import sqlite3

from flask import Blueprint, render_template, request
from werkzeug.security import generate_password_hash

from database import get_db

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

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password)),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            return "This email is already registered."
        finally:
            conn.close()

        return "Account created successfully."

    return render_template("auth/signup.html")