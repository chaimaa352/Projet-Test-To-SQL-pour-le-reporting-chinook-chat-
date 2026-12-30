from contextlib import closing
from langchain_core.tools import tool
from src.database import get_connection
from src.nodes import validate_sql
from src.security import proteger_connexion


def lister_tables() -> dict:
    """
    Explore la structure de la base SQLite :
    tables, colonnes, clés primaires et clés étrangères.
    """
    with closing(get_connection()) as connection:

        # 1. Récupérer les tables
        tables_info = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

        tables = []

        for table in tables_info:
            table_name = table["name"]

            # 2. Récupérer les colonnes et les clés primaires
            columns_info = connection.execute(
                f'PRAGMA table_info("{table_name}")'
            ).fetchall()

            columns = [
                {
                    "name": col["name"],
                    "type": col["type"],
                    "primary_key": bool(col["pk"]),
                    "nullable": not bool(col["notnull"])
                }
                for col in columns_info
            ]

            # 3. Récupérer les clés étrangères
            foreign_keys_info = connection.execute(
                f'PRAGMA foreign_key_list("{table_name}")'
            ).fetchall()

            foreign_keys = [
                {
                    "column": fk["from"],
                    "references_table": fk["table"],
                    "references_column": fk["to"]
                }
                for fk in foreign_keys_info
            ]

            # 4. Construire la description de la table
            tables.append({
                "name": table_name,
                "columns": columns,
                "foreign_keys": foreign_keys
            })

        return {"tables": tables}

def executer_sql(requete: str) -> list[dict]:
    """Vérifie puis exécute un SELECT et retourne au plus 100 dictionnaires."""
    query = validate_sql(requete)
    with closing(get_connection()) as connection:
        proteger_connexion(connection)
        return [dict(row) for row in connection.execute(query).fetchall()]

@tool('lister_tables')
def lister_tables_tool() -> dict:
    """Découvre les noms des tables disponibles dans Chinook."""
    return lister_tables()

@tool('executer_sql')
def executer_sql_tool(requete: str) -> list[dict]:
    """Exécute un SELECT SQLite en lecture seule avec au maximum 100 lignes."""
    return executer_sql(requete)
