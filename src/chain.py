from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.output_parsers import PydanticOutputParser
from src.model import get_model
from src.schema import get_schema
from src.prompts import build_prompt

class SQLResponse(BaseModel):
    sql: str = Field(min_length=1)
    explication: str = Field(min_length=1)

parser = PydanticOutputParser(pydantic_object=SQLResponse)

def generate_sql(question, prompt_version='v1', previous_sql='', error='', model_id=None) -> SQLResponse:
    """Génère ou corrige le SQL, sans jamais l'exécuter."""
    if not question.strip():
        raise ValueError('La question est vide')
    system = build_prompt(get_schema(), prompt_version, parser.get_format_instructions())
    content = question
    if previous_sql or error:
        content += f'\nPrevious SQL: {previous_sql}\nSQLite error: {error}\nCorrect the SQL.'
    response = get_model(model_id).invoke([SystemMessage(content=system), HumanMessage(content=content)])
    response_content = response.content
    if not isinstance(response_content, str):
        raise ValueError('Le modèle doit retourner une réponse textuelle.')
    try:
        return parser.parse(response_content)
    except Exception as exc:
        raise ValueError('Le modèle ne respecte pas le format SQLResponse attendu.') from exc
