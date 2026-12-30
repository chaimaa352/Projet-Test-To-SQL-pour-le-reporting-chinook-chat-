from lfx.custom.custom_component.component import Component
from lfx.io import DataInput, Output
from lfx.schema import Data

from src import nodes
from src.tools import executer_sql


class Text2SQLExecution(Component):
    display_name = '3. Exécution SQL'
    description = 'Exécute la requête validée, avec une correction en cas d’erreur.'
    icon = 'database'
    name = 'Text2SQLExecution'

    inputs = [DataInput(name='state_in', display_name='SQL vérifié')]
    outputs = [Output(name='state', display_name='Résultats', method='execute')]

    def execute(self) -> Data:
        state = dict(self.state_in.data)
        run = nodes.execution_node(executer_sql)

        while state.get('statut') != 'echec':
            state.update(run(state))
            if not state.get('erreur') or state.get('tentatives', 0) >= 2:
                break
            state.update(nodes.correct(state))
            if state.get('statut') != 'echec':
                state.update(nodes.verify(state))

        if state.get('erreur'):
            state['statut'] = 'echec'
            self.status = f"Échec : {state['erreur']}"
        elif state.get('statut') == 'echec':
            self.status = 'Aucune exécution'
        else:
            self.status = f"{len(state.get('resultat', []))} ligne(s)"
        return Data(data=state)
