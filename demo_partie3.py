from src.tools import lister_tables, executer_sql
from src.graph import build_graph
from src.agent import run_agent

if __name__ == '__main__':
    print(lister_tables())
    print(executer_sql('SELECT COUNT(*) AS factures FROM Invoice'))
    print(build_graph(executer_sql).invoke({'question': 'Combien de factures ?'}))
    print(run_agent('Liste les tables puis donne le nombre de factures.'))
