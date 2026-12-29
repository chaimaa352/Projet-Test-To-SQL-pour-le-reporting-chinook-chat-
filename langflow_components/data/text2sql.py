from lfx.custom.custom_component.component import Component
from lfx.io import DropdownInput, MessageTextInput, Output, StrInput
from lfx.schema import Message

from src.model import MODEL_ID, MODEL_IDS
from src.langflow_adapter import run_text2sql_flow


class Text2SQLAgent(Component):
    display_name = 'Text-to-SQL Agent'
    description = 'Interroge Chinook avec un modèle Qwen, son contexte et sa mémoire locale.'
    icon = 'database'
    name = 'Text2SQLAgent'

    inputs = [
        MessageTextInput(name='question', display_name='Question en français'),
        DropdownInput(
            name='model_id',
            display_name='Modèle',
            options=list(MODEL_IDS),
            value=MODEL_ID if MODEL_ID in MODEL_IDS else MODEL_IDS[1],
        ),
        StrInput(name='conversation_id', display_name='Identifiant de conversation', value=''),
        StrInput(name='context_notes', display_name='Contexte métier', value=''),
    ]
    outputs = [
        Output(display_name='Réponse', name='response', method='run_agent_flow'),
    ]

    def run_agent_flow(self) -> Message:
        response = run_text2sql_flow(
            question=self.question,
            model_id=self.model_id,
            conversation_id=self.conversation_id,
            context_notes=self.context_notes,
        )
        self.status = 'Réponse générée par le Text-to-SQL Agent.'
        return Message(text=response)
