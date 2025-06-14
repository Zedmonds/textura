from pathlib import Path

from textura.extraction.models import EventV1
from textura.vault.vault_writer import VaultWriter
from textura.vault.timeline_builder import TimelineBuilder


def test_timeline_builder_creates_links(test_workspace: Path):
    """TimelineBuilder should create timeline notes linking to event files."""
    writer = VaultWriter(workspace_path=str(test_workspace))

    sample_events_data = [
        {
            "timestamp": "2024-07-15",
            "description": "Launch Event",
            "source_file": "src1.txt",
            "chunk_id": "c1",
        },
        {
            "timestamp": "2024-07-20",
            "description": "Follow-up Meeting",
            "source_file": "src2.txt",
            "chunk_id": "c2",
        },
        {
            "timestamp": "2025-01-05",
            "description": "Kickoff 2025",
            "source_file": "src3.txt",
            "chunk_id": "c3",
        },
    ]

    events: list[EventV1] = []
    for data in sample_events_data:
        event = EventV1(**data)
        _, file_id = writer.write_event(event)
        event.file_id = file_id
        events.append(event)

    builder = TimelineBuilder(workspace_path=str(test_workspace), events=events)
    builder.build_timelines()

    timelines_path = test_workspace / "vault" / "timelines"

    year_2024 = timelines_path / "2024.md"
    year_2025 = timelines_path / "2025.md"
    month_2024_07 = timelines_path / "2024-07.md"
    month_2025_01 = timelines_path / "2025-01.md"

    assert year_2024.exists()
    assert year_2025.exists()
    assert month_2024_07.exists()
    assert month_2025_01.exists()

    year_content = year_2024.read_text()
    assert "- [[2024-07]]" in year_content

    month_content_2024 = month_2024_07.read_text()
    assert f"[[../../notes/events/{events[0].file_id}" in month_content_2024
    assert f"[[../../notes/events/{events[1].file_id}" in month_content_2024

    month_content_2025 = month_2025_01.read_text()
    assert f"[[../../notes/events/{events[2].file_id}" in month_content_2025


def test_year_only_timestamp_creates_year_note_only(test_workspace: Path) -> None:
    """Events with only a year should produce only yearly notes."""
    writer = VaultWriter(workspace_path=str(test_workspace))

    event = EventV1(
        timestamp="1999",
        description="Y2K buildup",
        source_file="src.txt",
        chunk_id="c1",
    )
    _, file_id = writer.write_event(event)
    event.file_id = file_id

    builder = TimelineBuilder(workspace_path=str(test_workspace), events=[event])
    builder.build_timelines()

    timelines_path = test_workspace / "vault" / "timelines"
    year_note = timelines_path / "1999.md"
    month_note = timelines_path / "1999-01.md"

    assert year_note.exists()
    assert not month_note.exists()
    assert "[[1999-" not in year_note.read_text()
