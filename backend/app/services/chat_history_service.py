
import json
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = BACKEND_DIR / "chat_history.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def initialize_chat_history_db():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                title TEXT NOT NULL DEFAULT 'New Chat',
                document_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        # Migrate existing databases without deleting old conversations.
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(conversations)"
            ).fetchall()
        ]

        if "user_id" not in columns:
            connection.execute(
                "ALTER TABLE conversations ADD COLUMN user_id TEXT"
            )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (
                    role IN ('user', 'assistant')
                ),
                content TEXT NOT NULL,
                sources TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
            )
            """
        )

        connection.commit()


def create_conversation(
    user_id,
    document_id=None,
    title="New Chat"
):
    conversation_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO conversations (
                id, user_id, title, document_id,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                conversation_id,
                user_id,
                title,
                document_id,
                timestamp,
                timestamp,
            ),
        )

    return get_conversation(conversation_id, user_id)


def get_conversation(conversation_id, user_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id),
        ).fetchone()

    return dict(row) if row else None


def list_conversations(user_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM conversations
            WHERE user_id = ?
            ORDER BY updated_at DESC
            """,
            (user_id,),
        ).fetchall()

    return [dict(row) for row in rows]


def save_message(
    conversation_id,
    user_id,
    role,
    content,
    sources=None,
):
    message_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    serialized_sources = (
        json.dumps(sources) if sources is not None else None
    )

    with get_connection() as connection:
        conversation = connection.execute(
            """
            SELECT title FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id),
        ).fetchone()

        if conversation is None:
            return None

        connection.execute(
            """
            INSERT INTO messages (
                id, conversation_id, role,
                content, sources, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                message_id,
                conversation_id,
                role,
                content,
                serialized_sources,
                timestamp,
            ),
        )

        new_title = conversation["title"]

        if role == "user" and new_title == "New Chat":
            new_title = content[:60]

        connection.execute(
            """
            UPDATE conversations
            SET title = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (new_title, timestamp, conversation_id, user_id),
        )

    return get_message(message_id)


def get_message(message_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM messages
            WHERE id = ?
            """,
            (message_id,),
        ).fetchone()

    if row is None:
        return None

    message = dict(row)

    if message["sources"]:
        message["sources"] = json.loads(message["sources"])
    else:
        message["sources"] = []

    return message


def get_conversation_messages(conversation_id, user_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT messages.*
            FROM messages
            INNER JOIN conversations
                ON messages.conversation_id = conversations.id
            WHERE messages.conversation_id = ?
              AND conversations.user_id = ?
            ORDER BY messages.created_at ASC
            """,
            (conversation_id, user_id),
        ).fetchall()

    messages = []

    for row in rows:
        message = dict(row)

        if message["sources"]:
            message["sources"] = json.loads(message["sources"])
        else:
            message["sources"] = []

        messages.append(message)

    return messages


def delete_conversation(conversation_id, user_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id),
        )

        return cursor.rowcount > 0
