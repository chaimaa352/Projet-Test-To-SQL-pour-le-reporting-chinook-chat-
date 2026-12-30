from contextlib import closing
from src.database import get_connection

def get_schema() -> str:
    """Décrit les colonnes, clés primaires et relations depuis les PRAGMA."""
    descriptions = []
    with closing(get_connection()) as connection:
        tables = connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
        for row in tables.fetchall():
            table = row['name']
            quoted = '"' + table.replace('"', '""') + '"'
            columns = connection.execute(f'PRAGMA table_info({quoted})').fetchall()
            fields = [f"{c['name']} {c['type']}" + (' PK' if c['pk'] else '') for c in columns]
            keys = connection.execute(f'PRAGMA foreign_key_list({quoted})').fetchall()
            relations = [f"{k['from']} -> {k['table']}.{k['to']}" for k in keys]
            descriptions.append(f"{table}({', '.join(fields)})" + (' FK: ' + '; '.join(relations) if relations else ''))
    return '\n'.join(descriptions)
