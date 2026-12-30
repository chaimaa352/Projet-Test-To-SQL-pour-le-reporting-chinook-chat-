from lfx.custom.custom_component.component import Component
from lfx.io import DataInput, Output
from lfx.schema import Message

from src import nodes


class Text2SQLReformulation(Component):
    display_name = '4. Reformulation'
    description = 'Présente le résultat en français.'
    icon = 'message-square'
    name = 'Text2SQLReformulation'

    inputs = [DataInput(name='state_in', display_name='Résultats')]
    outputs = [Output(name='response', display_name='Réponse', method='reformulate')]

    def reformulate(self) -> Message:
        state = dict(self.state_in.data)
        step = nodes.fail if state.get('statut') == 'echec' else nodes.reformulate
        state.update(step(state))

        text = state.get('reponse', '')
        if state.get('sql'):
            text += f"\n\nSQL :\n```sql\n{state['sql']}\n```"
        self.status = text
        return Message(text=text)
