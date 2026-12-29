# Contrat commun

| Fonction | Paramètres | Retour | Propriétaire |
|---|---|---|---|
| get_connection | aucun | sqlite3.Connection, fermeture par l'appelant | 1 |
| get_schema | aucun | str, tables/colonnes/PK/FK | 1 |
| get_model | model_id=None | ChatHuggingFace partagé par modèle, chargé au premier appel | 1 |
| generate_sql | question: str, prompt_version='v1', previous_sql='', error='', model_id=None | SQLResponse(sql: str, explication: str) | 1 |
| validate_sql | sql: str | str, SELECT plafonné ; ValueError si refus | 2 |
| build_graph | execute_sql: Callable[[str], list[dict]] | graphe compilé, .invoke(State) | 2 |
| lister_tables | aucun | dict avec tables/colonnes/PK/FK | 3 |
| executer_sql | requete: str | list[dict], exceptions SQLite propagées au graphe | 3 |
| parse_tool_call | text: str | dict JSON validé | 3 |
| run_tool | call: dict | résultat de l'outil MCP local appelé via stdio | 3 |
| run_agent | question: str, max_turns=4, model_id=None, conversation_id=None | dict(reponse, appels, erreur) | 3 |

`State` contient question, prompt_version, sql, explication, resultat, erreur,
model_id, tentatives, reponse, statut. Les champs sont facultatifs dans TypedDict pour
permettre les mises à jour partielles ; question est obligatoire à l'invocation.
Un appel neuf initialise tentatives à 0 et résultat à []. Chaque entrée dans
le nœud d'exécution incrémente tentatives, au maximum deux fois. Un refus de
validation ou un échec du parser arrête le graphe sans exécuter de SQL.

Les résultats sont `[{'colonne': valeur_sqlite}]`, ou `[]` si aucun résultat.
Utiliser des alias distincts dans les jointures pour éviter des noms dupliqués.
Les erreurs ne deviennent jamais de fausses lignes de résultat.
Le SQL affiché dans le graphe est la version vérifiée (sous-requête + LIMIT 100).
L'outil revalide aussi les requêtes pour l'agent ; une double enveloppe est sans effet
sur le nombre de lignes et conserve la limite plus restrictive de la requête initiale.

Dépendances : database → schema → prompts/chain ; model → chain/nodes/agent ;
chain/state → nodes → graph ; database/nodes → tools ; tools → agent ;
graph/tools/agent → main/app. Le graphe n'importe jamais tools.
La partie 1 n'importe aucun fichier des parties 2 ou 3.

Responsabilités et commandes : voir README.md et les démonstrations demo_partieN.py.
Les démonstrations chargent le vrai modèle sauf l'exécuteur explicitement simulé
de demo_partie2. Les tests utilisent des réponses LLM simulées et SQLite réel.

La mémoire conversationnelle locale est isolée par conversation_id dans
data/memory.sqlite et contient le contexte métier et les tours récents. L'agent agit
comme client Python du serveur MCP local, qui expose list_tables et execute_sql.
