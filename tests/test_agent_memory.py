from types import SimpleNamespace

import src.agent as agent
import src.memory as memory
from src.model import MODEL_ID


class FakeModel:
    def __init__(self):
        self.messages = []
        self.responses = iter((
            '{"tool":"lister_tables","args":{}}',
            '{"final":"Il y a des clients."}',
        ))

    def invoke(self, messages):
        self.messages.append(messages)
        return SimpleNamespace(content=next(self.responses))


def test_agent_receives_memory_and_saves_turn(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, 'MEMORY_PATH', tmp_path / 'memory.sqlite')
    memory.set_context('thread-1', 'Les ventes sont en euros dans la base.')
    memory.save_turn('thread-1', 'Question précédente', 'Réponse précédente', MODEL_ID)
    model = FakeModel()
    selected_models = []

    monkeypatch.setattr(agent, 'get_model', lambda model_id: selected_models.append(model_id) or model)
    monkeypatch.setattr(agent, 'get_schema', lambda: 'Customer(CustomerId)')
    monkeypatch.setattr(agent, 'run_tool', lambda call: {'tables': []})

    result = agent.run_agent(
        'Combien de clients ?',
        model_id=MODEL_ID,
        conversation_id='thread-1',
    )

    assert result['reponse'] == 'Il y a des clients.'
    assert selected_models == [MODEL_ID, MODEL_ID]
    system_prompt = model.messages[0][0].content
    assert 'Les ventes sont en euros' in system_prompt
    assert any(message.content == 'Question précédente' for message in model.messages[0])
    assert memory.get_context('thread-1')['messages'][-1]['question'] == 'Combien de clients ?'
