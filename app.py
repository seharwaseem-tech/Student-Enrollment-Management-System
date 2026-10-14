from flask import Flask

from modules.auth_module.auth import auth_bp

app = Flask(__name__)

# Register module blueprints
app.register_blueprint(auth_bp)


@app.route("/")
def home():
    return "Flask is running!"


if __name__ == "__main__":
    app.run(debug=True)