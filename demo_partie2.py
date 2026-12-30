"""Démonstration isolée : exécution simulée explicitement, mais génération LLM réelle."""
from src.graph import build_graph

if __name__ == '__main__':
    def simulation(sql):
        print('EXÉCUTION SIMULÉE pour la partie 2 :', sql)
        return [{'factures': 412}]
    print(build_graph(simulation).invoke({'question': 'Combien de factures ?', 'prompt_version': 'v1'}))
