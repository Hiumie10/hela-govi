"""SQLite persistence and password authentication for Hela Govi.

The database file is created automatically at ``hela-govi/data/hela_govi.db`` on
startup via :func:`init_db`. Guest sessions never call any write functions here,
so no user data or chat history is stored when continuing without login.
"""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import hmac
from pathlib import Path
import secrets
import sqlite3
from typing import Any, Iterator

DB_PATH = Path(__file__).resolve().parent / "data" / "hela_govi.db"
_PBKDF2_ITERATIONS = 200_000


@contextmanager
def _connect(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        with conn:
            yield conn
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create the local SQLite database and required tables if they do not exist."""
    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                identifier TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                preferred_lang TEXT NOT NULL DEFAULT 'si',
                preferred_crop TEXT NOT NULL DEFAULT 'paddy',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                crop_key TEXT NOT NULL,
                lang_code TEXT NOT NULL,
                interaction_id TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                text TEXT NOT NULL DEFAULT '',
                image_bytes BLOB,
                audio_bytes BLOB,
                audio_mime TEXT,
                tts_bytes BLOB,
                tts_error TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_conversations_user_updated
                ON conversations(user_id, updated_at DESC, id DESC);
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
                ON messages(conversation_id, id ASC);
            """
        )


def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    try:
        scheme, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
    except ValueError:
        return False

    candidate_hex = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(candidate_hex, expected_hex)


def _normalize_identifier(identifier: str) -> str:
    return identifier.strip().lower()


def _row_to_user_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "identifier": row["identifier"],
        "full_name": row["full_name"],
        "preferred_lang": row["preferred_lang"],
        "preferred_crop": row["preferred_crop"],
    }


def create_user(
    *,
    full_name: str,
    identifier: str,
    password: str,
    preferred_lang: str = "si",
    preferred_crop: str = "paddy",
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Create a new farmer account and return the public user record."""
    cleaned_name = full_name.strip()
    cleaned_id = _normalize_identifier(identifier)
    if not cleaned_name or not cleaned_id or not password:
        raise ValueError("missing_fields")
    if len(password) < 6:
        raise ValueError("weak_password")

    pw_hash = hash_password(password)
    with _connect(db_path) as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO users (identifier, full_name, password_hash, preferred_lang, preferred_crop)
                VALUES (?, ?, ?, ?, ?)
                """,
                (cleaned_id, cleaned_name, pw_hash, preferred_lang, preferred_crop),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("user_exists") from exc

        row = conn.execute(
            "SELECT id, identifier, full_name, preferred_lang, preferred_crop FROM users WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    return _row_to_user_dict(row)


def authenticate_user(
    identifier: str,
    password: str,
    db_path: Path = DB_PATH,
) -> dict[str, Any] | None:
    """Validate credentials and return the user dict, or None if invalid."""
    cleaned_id = _normalize_identifier(identifier)
    if not cleaned_id or not password:
        return None

    with _connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, identifier, full_name, password_hash, preferred_lang, preferred_crop
            FROM users
            WHERE identifier = ?
            """,
            (cleaned_id,),
        ).fetchone()

    if row is None or not verify_password(password, row["password_hash"]):
        return None
    return _row_to_user_dict(row)


def update_user_preferences(
    user_id: int,
    preferred_lang: str,
    preferred_crop: str,
    db_path: Path = DB_PATH,
) -> None:
    """Persist the logged-in user's language and crop preferences."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE users
            SET preferred_lang = ?, preferred_crop = ?
            WHERE id = ?
            """,
            (preferred_lang, preferred_crop, user_id),
        )


def create_conversation(
    *,
    user_id: int,
    title: str,
    crop_key: str,
    lang_code: str,
    db_path: Path = DB_PATH,
) -> int:
    """Create a new conversation row and return its ID."""
    short_title = (title.strip() or "Hela Govi Chat")[:80]
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO conversations (user_id, title, crop_key, lang_code)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, short_title, crop_key, lang_code),
        )
        return int(cur.lastrowid)


def update_conversation_interaction(
    conversation_id: int,
    interaction_id: str | None,
    db_path: Path = DB_PATH,
) -> None:
    """Store the latest Gemini interaction ID and refresh updated_at."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE conversations
            SET interaction_id = ?, updated_at = datetime('now')
            WHERE id = ?
            """,
            (interaction_id, conversation_id),
        )


def add_message(
    *,
    conversation_id: int,
    role: str,
    text: str = "",
    image_bytes: bytes | None = None,
    audio_bytes: bytes | None = None,
    audio_mime: str | None = None,
    tts_bytes: bytes | None = None,
    tts_error: str | None = None,
    db_path: Path = DB_PATH,
) -> int:
    """Persist a single chat turn message to SQLite and touch conversation updated_at."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO messages (
                conversation_id, role, text, image_bytes, audio_bytes, audio_mime, tts_bytes, tts_error
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                conversation_id,
                role,
                text,
                image_bytes,
                audio_bytes,
                audio_mime,
                tts_bytes,
                tts_error,
            ),
        )
        conn.execute(
            "UPDATE conversations SET updated_at = datetime('now') WHERE id = ?",
            (conversation_id,),
        )
        return int(cur.lastrowid)


def update_message_tts(
    message_id: int,
    *,
    tts_bytes: bytes | None,
    tts_error: str | None,
    db_path: Path = DB_PATH,
) -> bool:
    """Update generated speech details for a persisted assistant message."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE messages
            SET tts_bytes = ?, tts_error = ?
            WHERE id = ? AND role = 'assistant'
            """,
            (tts_bytes, tts_error, message_id),
        )
        return cur.rowcount > 0


def list_conversations(
    user_id: int,
    limit: int = 20,
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    """Return recent saved conversations for the given user."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, title, crop_key, lang_code, interaction_id, updated_at
            FROM conversations
            WHERE user_id = ?
            ORDER BY updated_at DESC, id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def get_conversation_messages(
    conversation_id: int,
    user_id: int,
    db_path: Path = DB_PATH,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Load a conversation and its ordered messages, verifying ownership."""
    with _connect(db_path) as conn:
        conv_row = conn.execute(
            """
            SELECT id, title, crop_key, lang_code, interaction_id, updated_at
            FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id),
        ).fetchone()
        if conv_row is None:
            return None, []

        msg_rows = conn.execute(
            """
            SELECT role, text, image_bytes, audio_bytes, audio_mime, tts_bytes, tts_error
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,),
        ).fetchall()

    messages: list[dict[str, Any]] = []
    for row in msg_rows:
        messages.append(
            {
                "role": row["role"],
                "text": row["text"],
                "image_bytes": row["image_bytes"],
                "audio_bytes": row["audio_bytes"],
                "audio_mime": row["audio_mime"] or "audio/wav",
                "tts_bytes": row["tts_bytes"],
                "tts_error": row["tts_error"],
            }
        )
    return dict(conv_row), messages


def delete_conversation(
    conversation_id: int,
    user_id: int,
    db_path: Path = DB_PATH,
) -> None:
    """Delete a saved conversation owned by user_id."""
    with _connect(db_path) as conn:
        conn.execute(
            "DELETE FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, user_id),
        )
