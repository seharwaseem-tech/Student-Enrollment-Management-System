"""Main file: creates the Flask app and registers the modules."""

from flask import Flask, render_template

from modules.auth_module.auth import auth_bp
from modules.auth_module.decorators import login_required
from modules.course_module.courses import course_bp
from modules.student_module.student import student_bp

app = Flask(__name__)
app.config.from_object("config")

# Register module blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(course_bp)
app.register_blueprint(student_bp)


@app.route("/")
def home():
    """Show a simple message that the application is running."""
    return "Flask is running!"


@app.route("/dashboard")
@login_required
def dashboard():
    """Show the dashboard page for the logged-in user."""
    return render_template("dashboard.html")


if __name__ == "__main__":
    app.run(debug=True)
