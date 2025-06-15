import importlib
import sys


def test_retrieval_agent_import_without_optional_deps(monkeypatch):
    """Module should import even if llama_index is missing."""
    # Simulate llama_index not being installed
    for mod in [m for m in list(sys.modules) if m.startswith("llama_index")]:
        monkeypatch.delitem(sys.modules, mod, raising=False)

    module = importlib.import_module("textura.agents.retrieval_agent")
    assert hasattr(module, "RetrievalAgent")
