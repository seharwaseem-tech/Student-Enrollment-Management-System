import os
import sys

# Allow "import database" and "import app" from the project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from werkzeug.security import generate_password_hash

import database
from app import app as flask_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A test client that uses a fresh temporary database."""
    monkeypatch.setattr(database, "DB_NAME", str(tmp_path / "test.db"))
    flask_app.config["TESTING"] = True

    database.init_db()
    conn = database.get_db()
    conn.execute("INSERT INTO departments (name) VALUES ('Computer Science')")
    conn.execute("INSERT INTO departments (name) VALUES ('Business Administration')")
    conn.execute(
        "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, 'admin')",
        ("Admin", "admin@test.com", generate_password_hash("admin123")),
    )
    conn.execute(
        "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, 'student')",
        ("Student", "student@test.com", generate_password_hash("student123")),
    )
    conn.commit()
    conn.close()

    return flask_app.test_client()


def login(client, email, password):
    return client.post("/login", data={"email": email, "password": password})


@pytest.fixture
def admin_client(client):
    login(client, "admin@test.com", "admin123")
    return client


@pytest.fixture
def student_client(client):
    login(client, "student@test.com", "student123")
    return client