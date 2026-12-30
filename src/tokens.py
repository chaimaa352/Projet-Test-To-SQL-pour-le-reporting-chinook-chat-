"""Comptage exact des tokens lus et produits par le modèle local."""
from contextlib import contextmanager
from contextvars import ContextVar

_compteur = ContextVar('compteur_tokens', default=None)


@contextmanager
def compter_tokens():
    """Cumule les tokens de tous les appels au modèle faits dans ce bloc."""
    total = {'entree': 0, 'sortie': 0, 'appels': 0}
    jeton = _compteur.set(total)
    try:
        yield total
    finally:
        _compteur.reset(jeton)


def brancher_compteur(modele) -> None:
    """Entoure modele.generate, qui reçoit et renvoie les identifiants de tokens."""
    generer = modele.generate

    def generer_et_compter(*args, **kwargs):
        sortie = generer(*args, **kwargs)
        total = _compteur.get()
        entree = kwargs.get('input_ids')
        if total is not None and entree is not None:
            sequences = getattr(sortie, 'sequences', sortie)
            total['entree'] += entree.shape[-1]
            total['sortie'] += sequences.shape[-1] - entree.shape[-1]
            total['appels'] += 1
        return sortie

    modele.generate = generer_et_compter


def resume_tokens(total: dict) -> str:
    return (f"Tokens : {total['entree']} en entrée + {total['sortie']} en sortie = "
            f"{total['entree'] + total['sortie']} ({total['appels']} appel(s) au modèle)")
