from lfx.custom.custom_component.component import Component
from lfx.io import DataInput, Output
from lfx.schema import Data

from src import nodes


class Text2SQLValidation(Component):
    display_name = '2. Validation SQL'
    description = 'Vérifie la requête avant toute exécution.'
    icon = 'shield-check'
    name = 'Text2SQLValidation'

    inputs = [DataInput(name='state_in', display_name='SQL généré')]
    outputs = [Output(name='state', display_name='SQL vérifié', method='validate')]

    def validate(self) -> Data:
        state = dict(self.state_in.data)
        if state.get('statut') != 'echec':
            state.update(nodes.verify(state))
        if state.get('statut') == 'echec':
            self.status = f"Refusé : {state.get('erreur', '')}"
        else:
            self.status = f"Validé : {state.get('sql', '')}"
        return Data(data=state)
