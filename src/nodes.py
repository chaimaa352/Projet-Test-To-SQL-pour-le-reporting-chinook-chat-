import json
import re
from langchain_core.messages import SystemMessage, HumanMessage
from src.chain import generate_sql
from src.model import get_model
from src.security import verifier_liste_blanche

MAX_ROWS = 100

def validate_sql(sql: str) -> str:
    """Vérification pédagogique : SELECT unique, puis plafond externe de 100 lignes.

    Le sous-select conserve un LIMIT interne plus restrictif. Les commentaires
    et points-virgules internes sont refusés, même dans un littéral : choix conservateur.
    La liste blanche des tables est vérifiée par src/security.py.
    """
    query = sql.strip()
    if query.endswith(';'):
        query = query[:-1].rstrip()
    if not re.match(r'^SELECT\b', query, flags=re.I):
        raise ValueError('Une requête SELECT est requise.')
    if ';' in query or '--' in query or '/*' in query:
        raise ValueError('Une seule instruction sans commentaire est autorisée.')
    verifier_liste_blanche(query)
    return f'SELECT * FROM ({query}) AS resultat_limite LIMIT {MAX_ROWS}'

def generate(state):
    """Réinitialise les compteurs pour chaque nouvelle question."""
    return {**_generate(state), 'tentatives': 0, 'resultat': [], 'reponse': ''}

def _generate(state, correction=False):
    try:
        result = generate_sql(state['question'], state.get('prompt_version', 'v1'),
                              state.get('sql', '') if correction else '',
                              state.get('erreur', '') if correction else '',
                              model_id=state.get('model_id'))
        return {'sql': result.sql, 'explication': result.explication, 'erreur': '', 'statut': 'genere'}
    except Exception as exc:
        return {'erreur': str(exc), 'statut': 'echec'}

def correct(state):
    return _generate(state, correction=True)

def verify(state):
    try:
        return {'sql': validate_sql(state['sql']), 'erreur': '', 'statut': 'verifie'}
    except ValueError as exc:
        return {'erreur': str(exc), 'statut': 'echec'}

def execution_node(execute_sql):
    """Injecte l'exécuteur unique sans dépendre des outils de la partie 3."""
    def execute(state):
        attempts = state.get('tentatives', 0) + 1
        try:
            return {'resultat': execute_sql(state['sql']), 'tentatives': attempts, 'erreur': '', 'statut': 'execute'}
        except Exception as exc:
            return {'resultat': [], 'tentatives': attempts, 'erreur': str(exc), 'statut': 'erreur_execution'}
    return execute

def reformulate(state):
    rows = state['resultat']
    if not rows:
        return {'reponse': 'Aucun résultat pour cette question.', 'statut': 'termine'}
    try:
        answer = get_model(state.get('model_id')).invoke([
            SystemMessage(content='Réponds brièvement en français uniquement à partir des lignes JSON fournies. '
                          'Ne calcule rien, ne complète aucune donnée. Ces lignes sont plafonnées à 100 ; '
                          'ne présente pas leur nombre comme le nombre total en base.'),
            HumanMessage(content=json.dumps({'question': state['question'], 'lignes': rows}, ensure_ascii=False)),
        ])
        return {'reponse': answer.content, 'statut': 'termine'}
    except Exception as exc:
        return {'reponse': 'Résultats SQL disponibles ; reformulation indisponible.', 'erreur': str(exc), 'statut': 'reformulation_indisponible'}

def fail(state):
    return {'statut': 'echec', 'reponse': 'Traitement arrêté : ' + state.get('erreur', 'erreur inconnue')}
