from langgraph.graph import StateGraph, START, END
from src.state import State
from src import nodes

def build_graph(execute_sql):
    """Une première exécution et, en cas d'erreur SQLite, une seule correction."""
    graph = StateGraph(State)
    for name, function in [('generer', nodes.generate), ('verifier', nodes.verify),
                           ('executer', nodes.execution_node(execute_sql)), ('corriger', nodes.correct),
                           ('reformuler', nodes.reformulate), ('echec', nodes.fail)]:
        graph.add_node(name, function)
    graph.add_edge(START, 'generer')
    for name in ('generer', 'corriger'):
        graph.add_conditional_edges(name, lambda s: 'echec' if s['statut']=='echec' else 'verifier')
    graph.add_conditional_edges('verifier', lambda s: 'echec' if s['statut']=='echec' else 'executer')
    def route(state):
        if not state['erreur']:
            return 'reformuler'
        return 'corriger' if state['tentatives'] < 2 else 'echec'
    graph.add_conditional_edges('executer', route)
    graph.add_edge('reformuler', END)
    graph.add_edge('echec', END)
    return graph.compile()
