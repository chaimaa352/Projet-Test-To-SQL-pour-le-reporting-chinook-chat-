from src.agent import run_agent
from src.memory import set_context
from src.model import MODEL_ID, resolve_model_id


def run_text2sql_flow(
    question: str,
    model_id: str = MODEL_ID,
    conversation_id: str = '',
    context_notes: str = '',
) -> str:
    """Entry point shared by the optional Langflow component."""
    selected_model = resolve_model_id(model_id)
    if conversation_id and context_notes.strip():
        set_context(conversation_id, context_notes)
    result = run_agent(
        question,
        model_id=selected_model,
        conversation_id=conversation_id or None,
    )
    return result['reponse']
