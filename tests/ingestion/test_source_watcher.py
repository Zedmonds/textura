from pathlib import Path

from textura.ingestion.source_watcher import SourceWatcher


def test_source_watcher_detects_modified_files(
    test_workspace: Path, test_source_dir: Path
) -> None:
    # Setup sample files
    file_a = test_source_dir / "a.txt"
    file_b = test_source_dir / "b.txt"
    file_a.write_text("alpha")
    file_b.write_text("beta")

    watcher = SourceWatcher(
        source_dir=str(test_source_dir), workspace_path=str(test_workspace)
    )

    first_run = watcher.get_new_files()
    assert set(first_run) == {file_a.resolve(), file_b.resolve()}

    for f in first_run:
        watcher.mark_as_ingested(f)

    assert watcher.get_new_files() == []

    # Modify one file
    file_a.write_text("alpha updated")

    modified = watcher.get_new_files()
    assert modified == [file_a.resolve()]

    watcher.mark_as_ingested(file_a)
    assert watcher.get_new_files() == []
