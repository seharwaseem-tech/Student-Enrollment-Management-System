from flask import Flask, session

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
    return "Flask is running!"


@app.route("/dashboard")
@login_required
def dashboard():
    return f"Dashboard: {session['name']} ({session['role']})"


if __name__ == "__main__":
    app.run(debug=True)