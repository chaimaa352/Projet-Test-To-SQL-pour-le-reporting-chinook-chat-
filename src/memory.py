from contextlib import contextmanager
from pathlib import Path
import os
import sqlite3
from typing import Generator

MEMORY_PATH = Path(
    os.getenv(
        'TEXT2SQL_MEMORY_PATH',
        str(Path(__file__).resolve().parents[1] / 'data' / 'memory.sqlite'),
    )
)
MAX_CONTEXT_CHARS = 5000


@contextmanager
def _connection() -> Generator[sqlite3.Connection, None, None]:
    MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(MEMORY_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys=ON')
    connection.executescript(
        '''
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            context_notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            model_id TEXT NOT NULL,
            sql TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, id DESC);
        '''
    )
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def set_context(conversation_id: str, context_notes: str) -> None:
    if not conversation_id.strip():
        raise ValueError('Un identifiant de conversation est requis.')
    if len(context_notes) > MAX_CONTEXT_CHARS:
        raise ValueError(f'Le contexte est limité à {MAX_CONTEXT_CHARS} caractères.')
    with _connection() as connection:
        connection.execute(
            '''
            INSERT INTO conversations (id, context_notes)
            VALUES (?, ?)
            ON CONFLICT(id) DO UPDATE SET
                context_notes=excluded.context_notes,
                updated_at=CURRENT_TIMESTAMP
            ''',
            (conversation_id, context_notes.strip()),
        )


def get_context(conversation_id: str | None, limit: int = 6) -> dict:
    if not conversation_id:
        return {'context_notes': '', 'messages': []}
    if limit < 0:
        raise ValueError('La limite de messages ne peut pas être négative.')
    with _connection() as connection:
        conversation = connection.execute(
            'SELECT context_notes FROM conversations WHERE id=?',
            (conversation_id,),
        ).fetchone()
        messages = connection.execute(
            '''
            SELECT question, answer, model_id, sql, created_at
            FROM messages
            WHERE conversation_id=?
            ORDER BY id DESC
            LIMIT ?
            ''',
            (conversation_id, limit),
        ).fetchall()
    return {
        'context_notes': conversation['context_notes'] if conversation else '',
        'messages': [dict(message) for message in reversed(messages)],
    }


def save_turn(
    conversation_id: str | None,
    question: str,
    answer: str,
    model_id: str,
    sql: str = '',
) -> None:
    if not conversation_id:
        return
    if not conversation_id.strip():
        raise ValueError('Un identifiant de conversation est requis.')
    with _connection() as connection:
        connection.execute(
            'INSERT OR IGNORE INTO conversations (id) VALUES (?)',
            (conversation_id,),
        )
        connection.execute(
            '''
            INSERT INTO messages (conversation_id, question, answer, model_id, sql)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (conversation_id, question, answer, model_id, sql),
        )
        connection.execute(
            'UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?',
            (conversation_id,),
        )


def clear_conversation(conversation_id: str) -> None:
    if not conversation_id.strip():
        raise ValueError('Un identifiant de conversation est requis.')
    with _connection() as connection:
        connection.execute('DELETE FROM conversations WHERE id=?', (conversation_id,))
