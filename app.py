"""Main file: creates the Flask app and registers the modules."""

from flask import Flask, redirect, render_template, session, url_for

from modules.auth_module.auth import auth_bp
from modules.auth_module.decorators import login_required
from modules.course_module.courses import course_bp
from modules.student_module.student import student_bp
from modules.history_module.history import history_bp

app = Flask(__name__)
app.config.from_object("config")

# Register module blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(course_bp)
app.register_blueprint(student_bp)
app.register_blueprint(history_bp)


@app.route("/")
def home():
    """Root page: welcome page, or the dashboard if the user is logged in."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("home.html")


@app.route("/dashboard")
@login_required
def dashboard():
    """Show the dashboard page for the logged-in user."""
    return render_template("dashboard.html")


if __name__ == "__main__":
    app.run(debug=False)
