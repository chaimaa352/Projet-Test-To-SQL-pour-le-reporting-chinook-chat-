"""Sécurité SQL : liste blanche (sqlglot) et contrôle SQLite."""
import sqlite3

import sqlglot
from sqlglot import exp

TABLES_AUTORISEES = {
    'album', 'artist', 'customer', 'employee', 'genre', 'invoice',
    'invoiceline', 'mediatype', 'playlist', 'playlisttrack', 'track',
}
FONCTIONS_INTERDITES = {'load_extension', 'randomblob', 'zeroblob'}


def verifier_liste_blanche(query: str) -> None:
    """Refuse tout ce qui n'est pas un SELECT unique sur les tables autorisées."""
    try:
        instructions = sqlglot.parse(query, read='sqlite')
    except sqlglot.errors.SqlglotError as exc:
        raise ValueError('Requête SQL illisible, donc refusée.') from exc
    if len(instructions) != 1 or not isinstance(instructions[0], (exp.Select, exp.SetOperation)):
        raise ValueError('Seule une instruction SELECT unique est autorisée.')
    arbre = instructions[0]
    if arbre.find(exp.With):
        raise ValueError('Les clauses WITH ne sont pas autorisées.')
    for table in arbre.find_all(exp.Table):
        if table.name.lower() not in TABLES_AUTORISEES or table.db.lower() not in ('', 'main'):
            raise ValueError(f'Table non autorisée : {table.sql()}')
    for condition in arbre.find_all(exp.In):
        if condition.args.get('field'):
            raise ValueError('La forme « IN table » n\'est pas autorisée.')
    for fonction in arbre.find_all(exp.Anonymous):
        if fonction.name.lower() in FONCTIONS_INTERDITES:
            raise ValueError(f'Fonction interdite : {fonction.name}')


def _autoriser(action, arg1, arg2, base, source):
    """Seconde barrière, appliquée par SQLite lui-même."""
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and arg1.lower() in TABLES_AUTORISEES:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and arg2.lower() not in FONCTIONS_INTERDITES:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def proteger_connexion(connection: sqlite3.Connection) -> None:
    """Limite les droits de la connexion."""
    connection.set_authorizer(_autoriser)
