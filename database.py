"""Creates the database tables for the whole project."""

import sqlite3

DB_NAME = "enrollment.db"


def get_db():
    """Open a connection to the database."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # access columns by name, e.g. user["email"]
    return conn


def init_db():
    """Create all tables if they do not exist."""
    conn = get_db()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS programs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department_id INTEGER NOT NULL,
                level TEXT NOT NULL CHECK (level IN ('BS', 'MS', 'PhD')),
                UNIQUE (department_id, level),
                FOREIGN KEY (department_id) REFERENCES departments (id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'student'
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_code TEXT NOT NULL UNIQUE,
                course_name TEXT NOT NULL,
                department_id INTEGER NOT NULL,
                level TEXT NOT NULL CHECK (level IN ('BS', 'MS', 'PhD')),
                fee REAL NOT NULL CHECK (fee >= 0),
                capacity INTEGER NOT NULL CHECK (capacity > 0),
                is_active INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (department_id) REFERENCES departments (id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS enrollments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'dropped')),
                enrolled_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES users (id),
                FOREIGN KEY (course_id) REFERENCES courses (id)
            )
        """)

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Database tables created successfully.")
