import types
from unittest.mock import MagicMock

from textura.agents.mystery_agent import MysteryAgent


def test_investigate_returns_lead_and_calls_search_with_k():
    mock_vs = MagicMock()
    mock_vs.search.return_value = [{"id": 1, "text": "clue"}]

    mystery = types.SimpleNamespace(question="Where is the artifact?")

    agent = MysteryAgent()
    result = agent.investigate(mystery, mock_vs)

    mock_vs.search.assert_called_once_with("Where is the artifact?", k=5)
    assert result == {
        "question": "Where is the artifact?",
        "results": [{"id": 1, "text": "clue"}],
    }
