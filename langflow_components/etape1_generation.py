from lfx.custom.custom_component.component import Component
from lfx.io import DropdownInput, MessageTextInput, Output
from lfx.schema import Data

from src import nodes
from src.model import MODEL_ID, MODEL_IDS


class Text2SQLGeneration(Component):
    display_name = '1. Génération SQL'
    description = 'Transforme la question en requête SQL avec Qwen.'
    icon = 'sparkles'
    name = 'Text2SQLGeneration'

    inputs = [
        MessageTextInput(name='question', display_name='Question en français'),
        DropdownInput(
            name='model_id',
            display_name='Modèle',
            options=list(MODEL_IDS),
            value=MODEL_ID if MODEL_ID in MODEL_IDS else MODEL_IDS[1],
        ),
        DropdownInput(name='prompt_version', display_name='Prompt', options=['v1', 'v2'], value='v2'),
    ]
    outputs = [Output(name='state', display_name='SQL généré', method='generate_sql')]

    def generate_sql(self) -> Data:
        state = {
            'question': self.question,
            'model_id': self.model_id,
            'prompt_version': self.prompt_version,
        }
        state.update(nodes.generate(state))
        self.status = state.get('sql') or state.get('erreur') or 'Aucun SQL généré'
        return Data(data=state)
