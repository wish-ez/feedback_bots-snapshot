import sqlite3
import hashlib
from typing import Optional, Tuple

DB_FILE = "feedback_cache.db"

def _get_connection() -> sqlite3.Connection:
    """Open a connection with row access by name."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def setup_database() -> None:
    """Create the dialogues table if missing."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dialogues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                bot_token_hash TEXT NOT NULL,
                forwarded_message_id INTEGER NOT NULL,
                original_message_id INTEGER NOT NULL,
                UNIQUE(bot_token_hash, forwarded_message_id)
            )
        """)
        conn.commit()

def _hash_token(token: str) -> str:
    """Hash a bot token for use as a storage key."""
    return hashlib.sha256(token.encode()).hexdigest()

def add_dialogue(
    user_id: int,
    chat_id: int,
    bot_token: str,
    forwarded_message_id: int,
    original_message_id: int
) -> None:
    """Store a mapping from a forwarded admin message to the original user message."""
    bot_token_hash = _hash_token(bot_token)
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO dialogues (user_id, chat_id, bot_token_hash, forwarded_message_id, original_message_id) VALUES (?, ?, ?, ?, ?)",
            (user_id, chat_id, bot_token_hash, forwarded_message_id, original_message_id)
        )
        conn.commit()

def find_dialogue(
    bot_token: str,
    forwarded_message_id: int
) -> Optional[Tuple[int, int]]:
    """Look up (user_id, original_message_id) by the admin-side forwarded message id."""
    bot_token_hash = _hash_token(bot_token)
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT user_id, original_message_id FROM dialogues WHERE bot_token_hash = ? AND forwarded_message_id = ?",
            (bot_token_hash, forwarded_message_id)
        )
        row = cursor.fetchone()
        if row:
            return row['user_id'], row['original_message_id']
    return None

def close_dialogue_by_original_message(bot_token: str, original_message_id: int) -> None:
    """Delete every mapping for a given original user message."""
    bot_token_hash = _hash_token(bot_token)
    with _get_connection() as conn:
        conn.execute(
            "DELETE FROM dialogues WHERE bot_token_hash = ? AND original_message_id = ?",
            (bot_token_hash, original_message_id)
        )
        conn.commit()
