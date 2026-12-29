from pathlib import Path
import sqlite3

DATABASE_PATH = Path(__file__).resolve().parents[1] / 'data' / 'database.sqlite'

def get_connection() -> sqlite3.Connection:
    """Ouvre la base existante en lecture seule ; l'appelant doit la fermer."""
    try:
        connection = sqlite3.connect(DATABASE_PATH.as_uri() + '?mode=ro', uri=True)
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA query_only=ON')
        return connection
    except sqlite3.Error as exc:
        raise RuntimeError('Base inaccessible. Lancez python scripts/prepare_database.py') from exc
