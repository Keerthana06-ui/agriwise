import sqlite3
import hashlib
from pathlib import Path

DB_PATH = Path(__file__).parent / "farmers.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT NOT NULL,
                state TEXT NOT NULL,
                district TEXT NOT NULL,
                land_size REAL NOT NULL,
                soil_type TEXT NOT NULL,
                farmer_type TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def register_user(full_name, username, email, phone, state, district,
                  land_size, soil_type, farmer_type, password):
    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO users (
                    full_name, username, email, phone, state, district,
                    land_size, soil_type, farmer_type, password_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                full_name.strip(),
                username.strip().lower(),
                email.strip().lower(),
                phone.strip(),
                state.strip(),
                district.strip(),
                float(land_size),
                soil_type,
                farmer_type,
                hash_password(password)
            ))
            conn.commit()
        return True, "Account created successfully! Please log in."
    except sqlite3.IntegrityError:
        return False, "Username or email already exists. Please try another."
    except Exception as e:
        return False, f"Registration failed: {e}"


def authenticate_user(username: str, password: str):
    with get_connection() as conn:
        cur = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password_hash = ?",
            (username.strip().lower(), hash_password(password))
        )
        row = cur.fetchone()
        return dict(row) if row else None
