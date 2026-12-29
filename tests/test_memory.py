import pytest

import src.memory as memory


def test_memory_keeps_context_and_recent_turns_isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, 'MEMORY_PATH', tmp_path / 'memory.sqlite')
    memory.set_context('conversation-a', 'Contexte de vente')
    memory.save_turn('conversation-a', 'Question 1', 'Réponse 1', 'qwen-1')
    memory.save_turn('conversation-b', 'Autre question', 'Autre réponse', 'qwen-2')

    result = memory.get_context('conversation-a')

    assert result['context_notes'] == 'Contexte de vente'
    assert [turn['question'] for turn in result['messages']] == ['Question 1']
    assert memory.get_context('conversation-b')['messages'][0]['answer'] == 'Autre réponse'


def test_memory_limits_context_and_can_be_cleared(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, 'MEMORY_PATH', tmp_path / 'memory.sqlite')
    memory.save_turn('conversation-a', 'Question', 'Réponse', 'qwen-1')

    with pytest.raises(ValueError, match='limité'):
        memory.set_context('conversation-a', 'x' * (memory.MAX_CONTEXT_CHARS + 1))

    memory.clear_conversation('conversation-a')
    assert memory.get_context('conversation-a') == {'context_notes': '', 'messages': []}
