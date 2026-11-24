"""Module 1: signup, login, logout and error pages."""

import sqlite3
import re

from flask import (
    Blueprint, flash, redirect, render_template, request, session, url_for
)
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db

auth_bp = Blueprint("auth", __name__, template_folder="templates")

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 6


def validate_signup(name, email, password):
    """Return an error message if the signup data is invalid, otherwise None."""
    if not name:
        return "Name is required."
    if not EMAIL_PATTERN.match(email):
        return "Please enter a valid email address."
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    return None


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    """Show the signup form and create a new student account."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        error = validate_signup(name, email, password)
        if error:
            flash(error, "error")
            return render_template("auth/signup.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("auth/signup.html")

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password)),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            flash("This email is already registered.", "error")
            return render_template("auth/signup.html")
        finally:
            conn.close()

        flash("Account created successfully. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form and log the user in."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user is None or not check_password_hash(user["password"], password):
            flash("Invalid email or password.", "error")
            return render_template("auth/login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["role"] = user["role"]
        return redirect(url_for("dashboard"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    """Log the user out and go back to the login page."""
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))



@auth_bp.app_errorhandler(404)
def page_not_found(_error):
    """Show the custom 404 page (page not found)."""
    return render_template("error.html", code=404, message="Page not found."), 404


@auth_bp.app_errorhandler(500)
def server_error(_error):
    """Show the custom 500 page (something went wrong on the server)."""
    return render_template(
        "error.html",
        code=500,
        message="Something went wrong on our side. Please try again.",
    ), 500
