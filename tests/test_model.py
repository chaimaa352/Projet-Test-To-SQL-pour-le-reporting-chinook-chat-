import sys
from types import SimpleNamespace

import pytest

import src.model as model


def test_model_cache_is_selected_by_id(monkeypatch):
    model._load_model.cache_clear()
    calls = []

    class FakePipeline:
        @classmethod
        def from_model_id(cls, model_id, **kwargs):
            calls.append(model_id)
            return SimpleNamespace(
                model_id=model_id,
                pipeline=SimpleNamespace(tokenizer=model_id),
            )

    class FakeChat:
        def __init__(self, llm, tokenizer):
            self.model_id = llm.model_id

    monkeypatch.setitem(
        sys.modules,
        'langchain_huggingface',
        SimpleNamespace(HuggingFacePipeline=FakePipeline, ChatHuggingFace=FakeChat),
    )

    first = model.get_model(model.MODEL_IDS[0])
    assert model.get_model(model.MODEL_IDS[0]) is first
    assert first.model_id == model.MODEL_IDS[0]
    assert model.get_model(model.MODEL_IDS[1]).model_id == model.MODEL_IDS[1]
    assert calls == list(model.MODEL_IDS)
    model._load_model.cache_clear()


def test_unknown_model_is_rejected(monkeypatch):
    monkeypatch.setattr(model, 'MODEL_ID', model.MODEL_IDS[1])

    with pytest.raises(ValueError, match='non pris en charge'):
        model.get_model('unknown/model')
