
import sqlite3
import uuid
import os
import bcrypt
import jwt

from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = BACKEND_DIR / "chat_history.db"

load_dotenv(BACKEND_DIR / ".env")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60 * 24


def get_auth_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_auth_db():
    with get_auth_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(
        password.encode("utf-8"),
        password_hash.encode("utf-8")
    )


def create_user(name: str, email: str, password: str):
    user_id = str(uuid.uuid4())
    password_hash = hash_password(password)

    try:
        with get_auth_connection() as connection:
            connection.execute(
                """
                INSERT INTO users
                (id, name, email, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    name,
                    email.lower(),
                    password_hash,
                    datetime.now(timezone.utc).isoformat()
                )
            )

        return {
            "id": user_id,
            "name": name,
            "email": email.lower()
        }

    except sqlite3.IntegrityError:
        return None


def authenticate_user(email: str, password: str):
    with get_auth_connection() as connection:
        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email.lower(),)
        ).fetchone()

    if not user:
        return None

    if not verify_password(password, user["password_hash"]):
        return None

    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"]
    }


def create_access_token(user_id: str):
    if not JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY is not configured")

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=TOKEN_EXPIRE_MINUTES
    )

    return jwt.encode(
        {
            "sub": user_id,
            "exp": expire
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )

def get_user_by_id(user_id: str):
    with get_auth_connection() as connection:
        user = connection.execute(
            """
            SELECT id, name, email
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

    if not user:
        return None

    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"]
    }
def get_user_by_id(user_id: str):
    with get_auth_connection() as connection:
        user = connection.execute(
            """
            SELECT id, name, email
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

    if user is None:
        return None

    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
    }
