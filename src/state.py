from typing import TypedDict

class State(TypedDict, total=False):
    """État partagé ; chaque nœud renvoie seulement les champs modifiés."""
    question: str
    prompt_version: str
    model_id: str
    sql: str
    explication: str
    resultat: list[dict]
    erreur: str
    tentatives: int
    reponse: str
    statut: str
