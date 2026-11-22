"""Module 1: login_required, admin_required and student_required decorators."""

from functools import wraps

from flask import redirect, session, url_for


def login_required(view):
    """Allow only logged-in users. Others are sent to the login page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped_view


def admin_required(view):
    """Allow only logged-in admins."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        if session.get("role") != "admin":
            return "Access denied: admins only.", 403
        return view(*args, **kwargs)
    return wrapped_view


def student_required(view):
    """Allow only logged-in students."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        if session.get("role") != "student":
            return "Access denied: students only.", 403
        return view(*args, **kwargs)
    return wrapped_view
