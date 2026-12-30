# Text-to-SQL pour le reporting

Prototype universitaire pour trois étudiants : question en français → SQL structuré
→ vérification → SQLite en lecture seule → réponse française. Un second mode explore
la même base via une boucle d'agent et deux outils réels. Interface terminal et Streamlit.

## Choix

Chinook 1.4.5 contient 11 tables : clients, factures, lignes de facture et catalogue musical.
Northwind offre commandes, fournisseurs, produits et expédition (le nombre de tables
varie selon la distribution), mais introduit davantage de notions commerciales pour
les petits modèles. Chinook donne un chemin court Customer → Invoice → InvoiceLine,
des jointures pédagogiques et un fichier SQLite officiel directement réutilisable.
Les 11 tables, colonnes, PK et FK ont été inspectées dans le fichier téléchargé.
Source et licence : https://github.com/lerocha/chinook-database (licence MIT).
Chinook est un dataset public d'exemple : ses clients sont fictifs selon son auteur ;
aucune donnée n'a été fabriquée ou transformée par ce projet.

Qwen/Qwen2.5-1.5B-Instruct est choisi pour une meilleure capacité attendue à suivre
les instructions que 0.5B, sans prétendre à une supériorité mesurée sur nos questions.
Le modèle fonctionne sur CPU ; prévoir plusieurs Go de RAM pour les poids et le
contexte (l'implémentation CPU charge par défaut en précision standard), et un premier
téléchargement conséquent. Pour un PC limité : MODEL_ID=Qwen/Qwen2.5-0.5B-Instruct.
Le cache get_model évite les rechargements dans le même processus.
Fiche : https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct
La génération utilise do_sample=False ; cela ne garantit pas la justesse du SQL.

## Installation

Python 3.11 ou 3.12 conseillé. Depuis la racine du projet :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/prepare_database.py
python -m pytest -q
python main.py
streamlit run app.py
```

Linux/macOS : remplacer l'activation par `source .venv/bin/activate`.
Si l'activation PowerShell est indisponible, utiliser directement
`.\.venv\Scripts\python.exe -m pip ...` et
`.\.venv\Scripts\python.exe -m streamlit run app.py`.
Aucun token n'est normalement requis pour le modèle public. Si nécessaire, définir
HF_TOKEN dans l'environnement, sans l'inscrire dans un fichier suivi par Git.
Changer de modèle avant le lancement, puis redémarrer le processus :

```powershell
$env:MODEL_ID='Qwen/Qwen2.5-0.5B-Instruct'
python main.py --prompt v2
python main.py --agent
```

Sous Linux/macOS : `export MODEL_ID=Qwen/Qwen2.5-0.5B-Instruct`.
Pour une reproduction stricte sous Windows/Python 3.12, utiliser
`python -m pip install -r requirements-verified.txt` (versions de l'environnement vérifié).
Les plages de requirements.txt permettent aussi une installation sur d'autres plateformes.
Les dépendances MCP et LangSmith sont incluses. Langflow est optionnel et s'installe
séparément avec `python -m pip install -r requirements-langflow.txt`.

Dans Streamlit, choisissez Qwen 0.5B ou Qwen 1.5B dans la barre latérale. Les poids
de chaque modèle sont téléchargés au premier usage et chargés une seule fois par processus.
L'agent conserve localement les derniers échanges et un contexte métier par conversation
dans `data/memory.sqlite`; le bouton d'effacement supprime cette mémoire.

## MCP local

Le serveur MCP Python de `src/mcp_server.py` expose `list_tables` et `execute_sql`.
L'agent est son client Python (`src/mcp_client.py`) : en mode agent, il démarre le serveur
local comme sous-processus stdio avec le même interpréteur Python, puis lui demande les
outils nécessaires. Il n'y a pas de configuration MCP JSON à créer.

L'outil SQL applique la même validation SELECT en lecture seule et la limite de 100 lignes
que l'application. Lancer `python -m src.mcp_server` directement n'est utile que si tu
le connectes depuis un autre hôte MCP qui sait démarrer un serveur Python stdio.

## LangSmith et évaluation

L'évaluation distante envoie les questions et résultats de référence vers LangSmith.
Elle est opt-in : définissez une clé valide dans l'environnement avant de lancer :

```powershell
$env:LANGSMITH_API_KEY='...'
$env:LANGSMITH_TRACING='true'
python -m scripts.evaluate_models
```

Le script exécute les 20 questions pour les deux modèles, mesure la réussite d'exécution
et l'égalité des lignes retournées, puis affiche les résultats. Pour un seul modèle :
`python -m scripts.evaluate_models --models Qwen/Qwen2.5-0.5B-Instruct`.
Ne mettez pas la clé dans le dépôt. LangSmith reçoit ces données uniquement quand le
script est lancé avec une clé.

## Langflow

Le composant visuel `Text-to-SQL Agent` se trouve dans `langflow_components/data`.
Langflow utilise une pile FastAPI/Pydantic distincte et doit être installé dans son
propre environnement. Langflow 1.9.0 avec `fastapi-pagination` 0.15.16 échoue pendant
`add_pagination`; `requirements-langflow.txt` demande Langflow 1.14.1 ou plus récent,
dont les dépendances incluent le correctif compatible.

Depuis la racine du projet, créez un environnement séparé et lancez Langflow dedans :

```powershell
py -3.11 -m venv .venv-langflow
.\.venv-langflow\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-langflow.txt
```

Ajoutez ensuite votre mot de passe local au fichier `.env` :

```text
LANGFLOW_SUPERUSER_PASSWORD=remplacer-par-un-mot-de-passe-local
```

Puis démarrez Langflow :

```powershell
.\scripts\run_langflow.ps1
```

Le lanceur fixe automatiquement la racine du projet, `PYTHONPATH` et le dossier
des composants avant de démarrer Langflow. Il peut être appelé depuis n'importe
quel dossier et transmet `.env` à Langflow avec `--env-file`. Langflow 1.14
exige un mot de passe administrateur ; remplacez le texte d'exemple par un mot
de passe local. `.env` est ignoré par Git : ne copiez pas ce secret dans un fichier suivi.
Redémarrez Langflow après avoir ajouté ou modifié un composant.
N'installez pas Langflow dans l'environnement standard `.venv` de l'application.
Le composant accepte la question, le modèle, un identifiant de conversation et des notes
de contexte. Réutilisez le même identifiant pour reprendre la mémoire locale de l'agent.

La base est incluse. Le script vérifie son SHA-256 et télécharge la version officielle
si elle manque. En cas d'échec réseau, télécharger manuellement
https://github.com/lerocha/chinook-database/releases/download/v1.4.5/Chinook_Sqlite.sqlite
vers data/database.sqlite, puis relancer le script pour contrôler l'empreinte.
La licence originale du dataset est dans data/LICENSE-Chinook.md.

## Organisation

| Chemins | Responsabilité |
|---|---|
| src/database.py, schema.py, model.py, prompts.py, chain.py | Base, schéma, modèles et génération |
| src/state.py, nodes.py, graph.py | Validation et workflow |
| src/tools.py, agent.py, memory.py, main.py, app.py | Outils, agent, mémoire et UI |
| src/mcp_server.py, src/mcp_client.py | Serveur et client MCP locaux en Python |
| langflow_components/, src/langflow_adapter.py | Composant visuel Langflow optionnel |
| scripts/evaluate_models.py, evaluation/ | Évaluation comparée LangSmith |
| scripts/prepare_database.py, data/ | Dataset reproductible |
| evaluation/questions.json | 20 références, jamais injectées au modèle |
| tests/, demo_partieN.py | Tests et démonstrations du prototype |
| CONTRACT.md, README.md, requirements*.txt, .gitignore | Personne 1 : fichiers communs |

Le contrat décrit les signatures publiques et le State. Le graphe reçoit l'exécuteur
en paramètre pour que la partie 2 soit testable avant l'ajout de la partie 3.

## Démonstration et tests

```text
python demo_partie1.py
python demo_partie2.py
python demo_partie3.py
python -m pytest -q
```

Les démos invoquent le vrai LLM ; demo_partie2 utilise uniquement un exécuteur simulé,
explicitement indiqué dans sa sortie. Les tests utilisent des modèles simulés pour ne
pas télécharger les poids ni envoyer de données à un service externe.

Exemples : « Combien de factures sont enregistrées ? », « Quel chiffre d'affaires par
pays ? », « Quels sont les cinq titres les plus vendus en quantité ? ».
Les montants utilisent Total pour les factures et UnitPrice × Quantity pour les lignes.
Aucune devise n'est inventée. Les tableaux sont plafonnés à 100 lignes.

## Limites de cette version

Deux tentatives d'exécution au total. Les échecs de parsing et de validation arrêtent
le traitement ; seuls les échecs d'exécution déclenchent une correction. L'agent a
quatre tours au maximum, réponse finale comprise, et affiche les observations réelles.
La reformulation par un petit LLM peut encore contenir des erreurs : consulter les
lignes SQL affichées. Le nombre de lignes affichées ne représente pas nécessairement
la taille complète du résultat. Une limite n'impose pas un plafond de temps de calcul.
La vérification SQL simple accepte SELECT uniquement, refuse les commentaires et les
points-virgules internes, et impose une limite externe. Elle peut donc refuser des
littéraux pourtant légitimes et ne constitue pas une analyse syntaxique complète.

La validation SQL reste pédagogique et n'est pas une analyse syntaxique complète.
LangSmith est utilisé par le script d'évaluation uniquement et requiert une clé.
Langflow est un composant local optionnel ; il n'est pas inclus dans les dépendances
standard. Ne pas exposer ce prototype publiquement.

## Contributions Git

Les démonstrations conservent le découpage pédagogique en trois parties. Le README
et CONTRACT.md décrivent l'installation, les limites et les signatures publiques.
