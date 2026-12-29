import argparse
import json
from src.graph import build_graph
from src.tools import executer_sql
from src.agent import run_agent
from src.model import MODEL_ID, MODEL_IDS

def main():
    parser = argparse.ArgumentParser(description='Reporting Chinook en langage naturel')
    parser.add_argument('--prompt', choices=['v1', 'v2'], default='v1')
    parser.add_argument('--model', choices=MODEL_IDS, default=MODEL_ID)
    parser.add_argument('--agent', action='store_true')
    args = parser.parse_args()
    graph = build_graph(executer_sql)
    while True:
        question = input('Question (quitter pour arrêter) : ').strip()
        if question.lower() in ('quitter', 'exit', 'q'):
            break
        if not question:
            continue
        try:
            result = run_agent(question, model_id=args.model) if args.agent else graph.invoke({
                'question': question,
                'prompt_version': args.prompt,
                'model_id': args.model,
            })
            print(json.dumps(result, ensure_ascii=False, indent=2))
        except Exception as exc:
            print('Erreur :', exc)

if __name__ == '__main__':
    main()
