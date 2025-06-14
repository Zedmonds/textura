from pathlib import Path

from textura.vault.vault_writer import VaultWriter, slugify
from textura.extraction.models import EventV1, MysteryV1


def test_vault_writer_creates_markdown_files(tmp_path: Path) -> None:
    writer = VaultWriter(workspace_path=str(tmp_path))

    event = EventV1(
        timestamp="2024-07-01",
        description="E2E Test Event",
        source_file="doc.txt",
        chunk_id="chunk1",
    )
    event_path, _ = writer.write_event(event)

    assert event_path.exists()
    assert event_path.name.startswith(f"event_{slugify(event.description)}_")
    assert event_path.suffix == ".md"
    assert "<!-- TEXTURA:_v1" in event_path.read_text()

    mystery = MysteryV1(
        question="Who built the temple?",
        context="A line from the scriptures",
        source_file="scripture.txt",
        chunk_id="chunk2",
        status="NEW",
    )
    mystery_path, _ = writer.write_mystery(mystery)

    assert mystery_path.exists()
    assert mystery_path.name.startswith(f"mystery_{slugify(mystery.question)}_")
    assert mystery_path.suffix == ".md"
    assert "<!-- TEXTURA:_v1" in mystery_path.read_text()
