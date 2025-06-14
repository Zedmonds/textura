from pathlib import Path

from tests.mocks.mock_llm_service import MockLLMService
from textura.agents.narrative_agent import NarrativeAgent
from textura.extraction.models import EventV1
from textura.vault.timeline_builder import TimelineBuilder


def make_long_text() -> str:
    words = [f"w{i}" for i in range(510)]
    text = " ".join(words)
    # include timeline links
    text += " [[timelines/2024.md]] [[timelines/2024-07.md]]"
    return text


def test_generate_narrative_creates_file(tmp_path: Path):
    events = [
        EventV1(
            timestamp="2024-07-01",
            description="Project started",
            source_file="d1.txt",
            chunk_id="c1",
            file_id="e1",
        ),
        EventV1(
            timestamp="2024-07-15",
            description="Milestone reached",
            source_file="d2.txt",
            chunk_id="c2",
            file_id="e2",
        ),
    ]

    # Build timelines so links make sense
    builder = TimelineBuilder(workspace_path=str(tmp_path), events=events)
    builder.build_timelines()

    mock_llm = MockLLMService()
    mock_llm.add_default_response(make_long_text())
    agent = NarrativeAgent(workspace_path=str(tmp_path), llm_client=mock_llm)

    narrative_path = agent.generate_narrative(events)
    assert narrative_path.exists()

    content = narrative_path.read_text()
    assert len(content.split()) >= 500
    assert "[[timelines/2024.md]]" in content
    assert "[[timelines/2024-07.md]]" in content
    assert mock_llm.get_request_count() == 1
