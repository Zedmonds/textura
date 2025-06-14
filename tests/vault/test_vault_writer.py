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
    assert event_path.name.startswith(f"event_{slugify(event.description)}")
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
    assert mystery_path.name.startswith(f"mystery_{slugify(mystery.question)}")
    assert mystery_path.suffix == ".md"
    assert "<!-- TEXTURA:_v1" in mystery_path.read_text()


def test_vault_writer_handles_duplicate_descriptions(tmp_path: Path) -> None:
    writer = VaultWriter(workspace_path=str(tmp_path))

    event1 = EventV1(
        timestamp="2024-01-01",
        description="Duplicate Event",
        source_file="doc1.txt",
        chunk_id="c1",
    )
    event2 = EventV1(
        timestamp="2024-01-02",
        description="Duplicate Event",
        source_file="doc2.txt",
        chunk_id="c2",
    )

    path1, id1 = writer.write_event(event1)
    path2, id2 = writer.write_event(event2)

    assert path1.exists() and path2.exists()
    assert path1 != path2
    assert id1 != id2
    assert path1.name == f"event_{slugify(event1.description)}.md"
    assert path2.name.startswith(f"event_{slugify(event2.description)}")
    assert path2.name != path1.name

    mystery1 = MysteryV1(
        question="Who built the temple?",
        context="Ctx1",
        source_file="s1.txt",
        chunk_id="c3",
        status="NEW",
    )
    mystery2 = MysteryV1(
        question="Who built the temple?",
        context="Ctx2",
        source_file="s2.txt",
        chunk_id="c4",
        status="NEW",
    )

    m_path1, m_id1 = writer.write_mystery(mystery1)
    m_path2, m_id2 = writer.write_mystery(mystery2)

    assert m_path1.exists() and m_path2.exists()
    assert m_path1 != m_path2
    assert m_id1 != m_id2
    assert m_path1.name == f"mystery_{slugify(mystery1.question)}.md"
    assert m_path2.name.startswith(f"mystery_{slugify(mystery2.question)}")
    assert m_path2.name != m_path1.name
