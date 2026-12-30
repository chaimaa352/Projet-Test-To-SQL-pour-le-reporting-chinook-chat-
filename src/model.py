import os
from functools import lru_cache

from src.tokens import brancher_compteur

MODEL_IDS = (
    'Qwen/Qwen2.5-1.5B-Instruct',
    'Qwen/Qwen2.5-3B-Instruct',
)
MODEL_ID = os.getenv('MODEL_ID', MODEL_IDS[1])


@lru_cache(maxsize=2)
def _load_model(model_id: str):
    """Charge une seule fois le modèle local, uniquement au premier appel."""
    from langchain_huggingface import HuggingFacePipeline, ChatHuggingFace
    llm = HuggingFacePipeline.from_model_id(
        model_id=model_id, task='text-generation',
        pipeline_kwargs={'max_new_tokens': 512, 'do_sample': False, 'return_full_text': False},
    )
    modele = getattr(llm.pipeline, 'model', None)
    if modele is not None:
        brancher_compteur(modele)
    return ChatHuggingFace(llm=llm, tokenizer=llm.pipeline.tokenizer)


def get_model(model_id: str | None = None):
    """Retourne l'un des deux modèles supportés, mis en cache séparément."""
    selected = resolve_model_id(model_id)
    return _load_model(selected)


def resolve_model_id(model_id: str | None = None) -> str:
    selected = MODEL_ID if model_id is None else model_id
    if selected not in MODEL_IDS:
        raise ValueError(f'Modèle non pris en charge : {selected}')
    return selected
