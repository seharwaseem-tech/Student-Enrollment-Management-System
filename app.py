from flask import Flask, redirect, session, url_for

from modules.auth_module.auth import auth_bp

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-before-final-submission"

# Register module blueprints
app.register_blueprint(auth_bp)


@app.route("/")
def home():
    return "Flask is running!"


@app.route("/dashboard")
def dashboard():
    # Temporary check. A reusable decorator will replace this in the next step.
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    return f"Dashboard: {session['name']} ({session['role']})"


if __name__ == "__main__":
    app.run(debug=True)