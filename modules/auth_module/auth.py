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
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 64
MAX_NAME_LENGTH = 100
MAX_EMAIL_LENGTH = 254
SYMBOLS = "!@#$%^&*()_+-=[]{};':\"\\|,.<>/?`~"
DB_ERROR = "Something went wrong. Please try again."

# Each rule is (check, message). A password must pass every rule.
PASSWORD_RULES = (
    (lambda p: len(p) >= MIN_PASSWORD_LENGTH,
     f"Password must be at least {MIN_PASSWORD_LENGTH} characters."),
    (lambda p: len(p) <= MAX_PASSWORD_LENGTH,
     f"Password must be at most {MAX_PASSWORD_LENGTH} characters."),
    (lambda p: any(ch.isupper() for ch in p),
     "Password must include at least 1 capital letter."),
    (lambda p: any(ch.islower() for ch in p),
     "Password must include at least 1 small letter."),
    (lambda p: any(ch.isdigit() for ch in p),
     "Password must include at least 1 number."),
    (lambda p: any(ch in SYMBOLS for ch in p),
     "Password must include at least 1 symbol (for example ! @ # $ %)."),
    (lambda p: not any(ch.isspace() for ch in p),
     "Password must not contain spaces."),
)


def validate_password(password):
    """Return the first broken password rule as a message, otherwise None."""
    for passes, message in PASSWORD_RULES:
        if not passes(password):
            return message
    return None


def validate_signup(name, email, password, confirm_password=None):
    """Return an error message if the signup data is invalid, otherwise None."""
    if not name:
        return "Name is required."
    if len(name) > MAX_NAME_LENGTH:
        return f"Name must be at most {MAX_NAME_LENGTH} characters."
    if len(email) > MAX_EMAIL_LENGTH or not EMAIL_PATTERN.match(email):
        return "Please enter a valid email address."
    password_error = validate_password(password)
    if password_error:
        return password_error
    if confirm_password is not None and password != confirm_password:
        return "Passwords do not match."
    return None


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    """Show the signup form and create a new student account."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        error = validate_signup(name, email, password, confirm_password)
        if error:
            flash(error, "error")
            return render_template("auth/signup.html")

        try:
            conn = get_db()
            try:
                conn.execute(
                    "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password)),
                )
                conn.commit()
            finally:
                conn.close()
        except sqlite3.IntegrityError:
            flash("This email is already registered.", "error")
            return render_template("auth/signup.html")
        except sqlite3.Error:
            flash(DB_ERROR, "error")
            return render_template("auth/signup.html")

        flash("Account created successfully. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form and log the user in."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("auth/login.html")

        try:
            conn = get_db()
            try:
                user = conn.execute(
                    "SELECT * FROM users WHERE email = ?", (email,)
                ).fetchone()
            finally:
                conn.close()
        except sqlite3.Error:
            flash(DB_ERROR, "error")
            return render_template("auth/login.html")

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
