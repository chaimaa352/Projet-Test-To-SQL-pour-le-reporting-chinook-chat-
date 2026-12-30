"""Compare les modèles Qwen sur les questions de référence via LangSmith."""
import argparse
import hashlib
import json
import os
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# Avant les imports de src, qui peuvent lire des variables d'environnement
load_dotenv(override=True)

from langsmith import Client, evaluate

from src.chain import generate_sql
from src.model import MODEL_IDS
from src.tools import executer_sql

QUESTIONS_PATH = Path(__file__).resolve().parents[1] / 'evaluation' / 'questions.json'


def _normalize_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, float):
        value = round(value, 6)
        return int(value) if value.is_integer() else value
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.hex()
    return value


def _to_values(rows: list[dict[str, Any]]) -> list[list[Any]]:
    """Convertit les lignes en listes pour préserver l'ordre des colonnes."""
    return [[_normalize_value(v) for v in row.values()] for row in rows]


def _canonical_rows(rows: list[list[Any]], ordered: bool) -> list[str]:
    values = [
        json.dumps([_normalize_value(v) for v in row], ensure_ascii=False)
        for row in rows
    ]
    return values if ordered else sorted(values)


def _execution_success(run: Any, example: Any) -> dict:
    output = run.outputs or {}
    return {'key': 'sql_execution_success', 'score': bool(output.get('execution_ok'))}


def _exact_result_match(run: Any, example: Any) -> dict:
    output = run.outputs or {}
    expected = example.outputs or {}
    ordered = expected.get('ordered', False)
    match = (
        bool(output.get('execution_ok'))
        and _canonical_rows(output.get('rows', []), ordered)
        == _canonical_rows(expected.get('rows', []), ordered)
    )
    return {'key': 'exact_result_match', 'score': match}


def _load_examples() -> list[dict]:
    questions = json.loads(QUESTIONS_PATH.read_text(encoding='utf-8'))
    examples = []
    for item in questions:
        sql = item['sql_reference']
        examples.append({
            'inputs': {'question': item['question']},
            'outputs': {
                'rows': _to_values(executer_sql(sql)),
                'ordered': bool(re.search(r'\border\s+by\b', sql, re.IGNORECASE)),
            },
            'metadata': {
                'id': item['id'],
                'category': item['categorie'],
                'difficulty': item['niveau'],
            },
        })
    return examples


def _get_or_create_dataset(client: Client, examples: list[dict]) -> str:
    """Réutilise le dataset tant que les questions et les résultats sont identiques."""
    payload = json.dumps(examples, ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()[:8]
    name = f'text2sql-chinook-{digest}'

    if not client.has_dataset(dataset_name=name):
        dataset = client.create_dataset(
            dataset_name=name,
            description='Questions de référence locales pour comparer les modèles Qwen.',
        )
        client.create_examples(dataset_id=dataset.id, examples=examples)
    return name


def _target_for(model_id: str):
    def target(inputs: dict) -> dict:
        sql = ''
        try:
            sql = generate_sql(inputs['question'], model_id=model_id).sql
            rows = _to_values(executer_sql(sql))
            return {'sql': sql, 'rows': rows, 'execution_ok': True}
        except Exception as exc:
            return {'sql': sql, 'rows': [], 'execution_ok': False, 'error': repr(exc)}

    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', nargs='+', choices=MODEL_IDS, default=list(MODEL_IDS))
    parser.add_argument('--project', default='text2sql-chinook-evaluation',
                        help='Projet des traces hors expériences.')
    args = parser.parse_args()

    if not (os.getenv('LANGSMITH_API_KEY') or os.getenv('LANGCHAIN_API_KEY')):
        raise SystemExit('Définir LANGSMITH_API_KEY pour envoyer les évaluations à LangSmith.')
    os.environ.setdefault('LANGSMITH_TRACING', 'true')
    os.environ.setdefault('LANGSMITH_PROJECT', args.project)

    client = Client()
    dataset_name = _get_or_create_dataset(client, _load_examples())

    for model_id in args.models:
        results = evaluate(
            _target_for(model_id),
            data=dataset_name,
            evaluators=[_execution_success, _exact_result_match],
            experiment_prefix=f"Chinook {model_id.split('/')[-1]}",
            description='Comparaison des résultats SQL sur evaluation/questions.json.',
            metadata={'model_id': model_id},
            max_concurrency=1,
            client=client,
        )
        print(f'\nRésultats LangSmith pour {model_id}:')
        print(results.to_pandas().to_string(index=False))


if __name__ == '__main__':
    main()