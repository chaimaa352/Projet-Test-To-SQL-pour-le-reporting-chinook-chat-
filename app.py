
import os
from uuid import uuid4

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from src.agent import run_agent
from src.graph import build_graph
from src.memory import clear_conversation, get_context, set_context
from src.model import MODEL_ID, MODEL_IDS
from src.schema import get_schema
from src.tokens import compter_tokens, resume_tokens
from src.tools import executer_sql


LANGFLOW_URL = (
    os.getenv("LANGFLOW_URL") or "http://localhost:7860"
).rstrip("/")
LANGFLOW_API_KEY = os.getenv("LANGFLOW_API_KEY")
LANGFLOW_FLOW_ID = os.getenv("LANGFLOW_FLOW_ID")
LANGFLOW_NODE_ID = os.getenv("LANGFLOW_NODE_ID")

MODE_GRAPH = "Text-to-SQL avec LangGraph"
MODE_AGENT = "Agent d’exploration"
MODE_LANGFLOW = "Via Langflow"


def appeler_langflow(
    question: str,
    model_id: str,
    conversation_id: str,
    context_notes: str,
) -> str:

    if not (
        LANGFLOW_API_KEY
        and LANGFLOW_FLOW_ID
        and LANGFLOW_NODE_ID
    ):
        raise RuntimeError(
            "Définissez LANGFLOW_API_KEY, LANGFLOW_FLOW_ID "
            "et LANGFLOW_NODE_ID avant de lancer Streamlit."
        )

    response = requests.post(
        f"{LANGFLOW_URL}/api/v1/run/{LANGFLOW_FLOW_ID}",
        headers={"x-api-key": LANGFLOW_API_KEY},
        json={
            "input_value": question,
            "input_type": "chat",
            "output_type": "chat",
            "session_id": conversation_id,
            "tweaks": {
                LANGFLOW_NODE_ID: {
                    "model_id": model_id,
                    "conversation_id": conversation_id,
                    "context_notes": context_notes,
                }
            },
        },
        timeout=600,
    )

    response.raise_for_status()

    try:
        return response.json()["outputs"][0]["outputs"][0][
            "results"
        ]["message"]["text"]

    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            "Réponse Langflow inattendue : vérifiez que le flux "
            "finit par Chat Output."
        ) from exc


def _new_conversation() -> None:
    conversation_id = str(uuid4())

    st.session_state.conversation_id = conversation_id
    st.session_state.context_editor = ""
    st.session_state.context_editor_conversation_id = conversation_id


def _clear_current_conversation() -> None:
    conversation_id = st.session_state.conversation_id

    if conversation_id.strip():
        clear_conversation(conversation_id)
        st.session_state.context_editor = ""
        st.session_state.context_editor_conversation_id = conversation_id


# --------------------------------------------------
# Configuration de l'application
# --------------------------------------------------

st.set_page_config(
    page_title="Reporting Chinook",
    layout="wide",
)

st.title("Assistant Text-to-SQL pour le reporting")

st.write(
    "Posez vos questions en langage naturel et obtenez "
    "des réponses à partir de la base de données."
)

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid4())


# --------------------------------------------------
# Barre latérale
# --------------------------------------------------

with st.sidebar:

    st.write("Dataset : Chinook 1.4.5")

    st.button(
        "Nouvelle conversation",
        on_click=_new_conversation,
    )

    st.text_input(
        "Identifiant de conversation (à conserver pour la reprendre)",
        key="conversation_id",
    )

    model_id = st.selectbox(
        "Modèle local",
        MODEL_IDS,
        index=MODEL_IDS.index(MODEL_ID)
        if MODEL_ID in MODEL_IDS
        else 1,
        format_func=lambda value: (
            "Qwen 1.5B"
            if value == MODEL_IDS[0]
            else "Qwen 3B"
        ),
    )

    st.caption(
        "Poids téléchargés au premier usage et conservés "
        "en cache pendant le processus."
    )

    mode = st.radio(
        "Mode",
        [MODE_GRAPH, MODE_AGENT, MODE_LANGFLOW],
    )

    version = st.selectbox(
        "Prompt (mode Text-to-SQL uniquement)",
        ["v1", "v2"],
        format_func=lambda v: (
            "V1 — Zero-shot"
            if v == "v1"
            else "V2 — Few-shot"
        ),
        disabled=mode != MODE_GRAPH,
    )

    memory = get_context(st.session_state.conversation_id)

    if (
        st.session_state.get("context_editor_conversation_id")
        != st.session_state.conversation_id
    ):
        st.session_state.context_editor = memory["context_notes"]
        st.session_state.context_editor_conversation_id = (
            st.session_state.conversation_id
        )

    st.text_area(
        "Contexte mémorisé pour l’agent",
        key="context_editor",
        max_chars=5000,
        help="Notes métier locales injectées dans le contexte de l’agent.",
    )

    if st.button(
        "Enregistrer le contexte",
        disabled=not st.session_state.conversation_id.strip(),
    ):
        set_context(
            st.session_state.conversation_id,
            st.session_state.context_editor,
        )
        st.success("Contexte enregistré localement.")

    st.button(
        "Effacer la mémoire de cette conversation",
        on_click=_clear_current_conversation,
        disabled=not st.session_state.conversation_id.strip(),
    )

    with st.expander("Schéma de la base"):
        try:
            st.code(get_schema(), language="text")
        except Exception as exc:
            st.error(str(exc))


# --------------------------------------------------
# Historique des conversations
# --------------------------------------------------

for turn in memory["messages"]:

    with st.chat_message("user"):
        st.write(turn["question"])

    with st.chat_message("assistant"):
        st.write(turn["answer"])

        st.caption("Modèle : " + turn["model_id"])

        tokens = st.session_state.get("tokens", {}).get(
            (
                st.session_state.conversation_id,
                turn["question"],
                turn["answer"],
            )
        )

        if tokens:
            st.caption(tokens)


# --------------------------------------------------
# Zone principale
# --------------------------------------------------

st.caption(
    "Exemples : Combien de factures ? • "
    "Quel chiffre d’affaires par pays ? • "
    "Quels sont les cinq titres les plus vendus en quantité ?"
)

question = st.text_area("Votre question en français")


# --------------------------------------------------
# Exécution
# --------------------------------------------------

if st.button("Exécuter", type="primary"):

    if not question.strip():

        st.warning("Saisissez une question.")

    else:

        try:

            # Le comptage des tokens est utilisé uniquement
            # pour les modes locaux.
            if mode == MODE_LANGFLOW:

                with st.spinner(
                    "Traitement via Langflow en cours..."
                ):
                    response = appeler_langflow(
                        question,
                        model_id,
                        st.session_state.conversation_id,
                        st.session_state.context_editor,
                    )

                st.write(response)
                st.caption(
                    "Tokens : non disponibles via Langflow."
                )

            else:

                with st.spinner(
                    "Traitement local en cours ; le premier "
                    "chargement peut prendre plusieurs minutes..."
                ), compter_tokens() as total:

                    if mode == MODE_GRAPH:

                        result = build_graph(
                            executer_sql
                        ).invoke(
                            {
                                "question": question,
                                "prompt_version": version,
                                "model_id": model_id,
                            }
                        )

                        if result.get("sql"):
                            st.code(
                                result["sql"],
                                language="sql",
                            )

                            st.write(
                                result.get("explication", "")
                            )

                        rows = result.get("resultat", [])

                        st.caption(
                            f"{len(rows)} ligne(s) retournée(s) ; "
                            "plafond de 100 lignes"
                        )

                        if rows:
                            st.dataframe(
                                rows,
                                width="stretch",
                            )

                        elif result.get("statut") == "termine":
                            st.info("Aucun résultat.")

                        attempts = result.get("tentatives", 0)

                        st.caption(
                            f"{attempts} tentative(s) d’exécution"
                        )

                        if attempts > 1:
                            st.info(
                                "Une correction automatique a été effectuée."
                            )

                        if result.get("erreur"):
                            st.error(result["erreur"])

                        if result.get("statut") == "termine":
                            st.success(result["reponse"])
                        else:
                            st.warning(result["reponse"])

                    else:

                        result = run_agent(
                            question,
                            model_id=model_id,
                            conversation_id=(
                                st.session_state.conversation_id or None
                            ),
                        )

                        for index, call in enumerate(
                            result["appels"], 1
                        ):
                            with st.expander(
                                f"Appel {index} : {call['tool']}"
                            ):
                                st.json(call)

                        if result["erreur"]:
                            st.error(result["erreur"])

                        if result.get("avertissement"):
                            st.warning(
                                result["avertissement"]
                            )

                        st.write(result["reponse"])

                # Résumé des tokens après le traitement
                texte = resume_tokens(total)

                st.caption(texte)

                st.session_state.setdefault(
                    "tokens", {}
                )[
                    (
                        st.session_state.conversation_id,
                        question,
                        result["reponse"],
                    )
                ] = texte

        except Exception as exc:

            st.error(str(exc))
