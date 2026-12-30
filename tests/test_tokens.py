from types import SimpleNamespace

from src.tokens import brancher_compteur, compter_tokens


def test_tokens_cumules_sur_plusieurs_appels():
    modele = SimpleNamespace(generate=lambda **kwargs: SimpleNamespace(shape=(1, 15)))
    brancher_compteur(modele)
    with compter_tokens() as total:
        modele.generate(input_ids=SimpleNamespace(shape=(1, 10)))
        modele.generate(input_ids=SimpleNamespace(shape=(1, 10)))
    assert total == {'entree': 20, 'sortie': 10, 'appels': 2}
