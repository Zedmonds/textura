import json
import os
import re  # Added import
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np  # For creating dummy embeddings if needed for anchors
import pytest

# Define paths for test artifacts
TEST_WORKSPACE_DIR = Path(__file__).parent / "_test_integration_workspace"
TEST_SOURCE_DATA_DIR = TEST_WORKSPACE_DIR / "source_data"
TEST_VAULT_NOTES_EVENTS_DIR = TEST_WORKSPACE_DIR / "vault" / "notes" / "events"
TEST_ANCHORS_FILE = TEST_WORKSPACE_DIR / "config" / "test_dewey_anchors.json"


# Helper function to run CLI commands
def run_textura_cli(command_args: list[str]) -> subprocess.CompletedProcess:
    base_command = [sys.executable, "-m", "textura.cli"]
    # Ensure workspace is always targeted to the test workspace
    full_command = base_command + command_args
    print(f"Running command: {' '.join(full_command)}")
    # Set PYTHONPATH to ensure textura module is found
    env = os.environ.copy()
    project_root = str(Path(__file__).parent.parent.parent)
    current_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{project_root}{os.pathsep}{current_pythonpath}"
    print(f"Using PYTHONPATH: {env['PYTHONPATH']}")
    return subprocess.run(
        full_command, capture_output=True, text=True, check=False, env=env
    )


@pytest.fixture(scope="module")
def setup_test_environment():
    # Clean up before test run
    if TEST_WORKSPACE_DIR.exists():
        shutil.rmtree(TEST_WORKSPACE_DIR)

    TEST_WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    TEST_SOURCE_DATA_DIR.mkdir(parents=True, exist_ok=True)
    (TEST_WORKSPACE_DIR / "config").mkdir(parents=True, exist_ok=True)
    TEST_VAULT_NOTES_EVENTS_DIR.mkdir(parents=True, exist_ok=True)  # For dummy notes

    # 1. Create sample raw documents
    (TEST_SOURCE_DATA_DIR / "doc1.txt").write_text(
        "This document is about cats and their behavior."
    )
    (TEST_SOURCE_DATA_DIR / "doc2.txt").write_text(
        "A treatise on the philosophy of dogs."
    )
    (TEST_SOURCE_DATA_DIR / "doc3.txt").write_text(
        "The economics of pet food industry, especially for birds."
    )

    # 2. Create a sample anchors file for a test scheme (e.g., "test_dewey")
    #    Dimension should match the output of the embedder
    #    (e.g., BAAI/bge-small-en-v1.5 is 384)
    dim = 384
    anchor_data = {
        "category_A_cats": (np.array([1.0] + [0.0] * (dim - 1))).tolist(),
        "category_B_dogs": (np.array([0.0, 1.0] + [0.0] * (dim - 2))).tolist(),
        "category_C_birds": (np.array([0.0, 0.0, 1.0] + [0.0] * (dim - 3))).tolist(),
    }
    with open(TEST_ANCHORS_FILE, "w") as f:
        json.dump(anchor_data, f)

    # 3. Initialize Textura workspace
    result = run_textura_cli(["--workspace", str(TEST_WORKSPACE_DIR), "init"])
    assert result.returncode == 0, f"init failed: {result.stdout}\n{result.stderr}"

    yield  # Test runs here

    # Teardown: Clean up workspace after tests
    # shutil.rmtree(TEST_WORKSPACE_DIR) # Comment out to inspect artifacts


def test_task_aware_embedding_and_classification_pipeline(setup_test_environment):
    workspace_arg = ["--workspace", str(TEST_WORKSPACE_DIR)]

    # 4. Ingest documents with task priming
    ingest_scheme = "test_dewey"  # Matches the scheme in anchors file
    cmd_ingest = workspace_arg + [
        "ingest",
        "--source",
        str(TEST_SOURCE_DATA_DIR),
        "--task-prime",
        ingest_scheme,
    ]
    result = run_textura_cli(cmd_ingest)
    assert result.returncode == 0, f"ingest failed: {result.stdout}\n{result.stderr}"

    # Verify that docs.jsonl was created
    docs_jsonl_path = TEST_WORKSPACE_DIR / "index" / "docs.jsonl"
    assert docs_jsonl_path.exists(), "docs.jsonl not found after ingest"

    # 5. Simulate weave process: Manually create vault notes and update docs.jsonl with file_id
    doc_file_mapping = {
        "doc1.txt": "event_cats_behavior",
        "doc2.txt": "event_dogs_philosophy",
        "doc3.txt": "event_birds_economics",
    }

    for original_filename, note_file_id in doc_file_mapping.items():
        # Ensure source_file in metadata matches the key from doc_file_mapping
        note_content = f"# Event: Some content for {original_filename}\n\n<!-- TEXTURA:_v1 {json.dumps({'id': note_file_id, 'type': 'EventV1', 'source_file': original_filename})} -->"
        (TEST_VAULT_NOTES_EVENTS_DIR / f"{note_file_id}.md").write_text(note_content)

    temp_docs_data = []
    if docs_jsonl_path.exists() and docs_jsonl_path.stat().st_size > 0:
        with open(docs_jsonl_path, "r") as f:
            for line in f:
                if not line.strip():
                    continue
                doc_data = json.loads(line)
                source_file = doc_data.get("source_file")
                if source_file in doc_file_mapping:
                    doc_data["file_id"] = doc_file_mapping[source_file]
                temp_docs_data.append(doc_data)

    with open(docs_jsonl_path, "w") as f:
        for doc_data in temp_docs_data:
            f.write(json.dumps(doc_data) + "\n")

    # 6. Run classify command
    cmd_classify = workspace_arg + [
        "classify",
        "--scheme",
        ingest_scheme,
        "--anchors-file",
        str(TEST_ANCHORS_FILE),
    ]
    result = run_textura_cli(cmd_classify)
    assert result.returncode == 0, f"classify failed: {result.stdout}\n{result.stderr}"

    # 7. Verification
    # 7.1 Verify docs.jsonl for classification metadata
    classified_docs_count = 0  # Renamed from classified_docs_found
    with open(docs_jsonl_path, "r") as f:
        for line in f:
            if not line.strip():
                continue
            doc_data = json.loads(line)
            if "shelf_id" in doc_data and "shelf_score" in doc_data:
                classified_docs_count += 1
                assert doc_data["classification_scheme"] == ingest_scheme
                assert isinstance(doc_data["shelf_id"], str)
                assert isinstance(doc_data["shelf_score"], float)

                source_file = doc_data.get("source_file")
                if source_file == "doc1.txt":
                    assert doc_data["shelf_id"] == "category_A_cats", (
                        f"Doc1 (cats) classified as {doc_data['shelf_id']}"
                    )
                elif source_file == "doc2.txt":
                    assert doc_data["shelf_id"] == "category_B_dogs", (
                        f"Doc2 (dogs) classified as {doc_data['shelf_id']}"
                    )
                elif source_file == "doc3.txt":
                    assert doc_data["shelf_id"] == "category_C_birds", (
                        f"Doc3 (birds) classified as {doc_data['shelf_id']}"
                    )

    assert classified_docs_count >= len(doc_file_mapping), (
        f"Expected at least {len(doc_file_mapping)} classified docs, found {classified_docs_count}. Check if docs.jsonl is populated: {docs_jsonl_path.read_text()}"
    )

    # 7.2 Verify vault notes for classification metadata
    updated_notes_count = 0
    for original_filename, note_file_id in doc_file_mapping.items():
        note_path = TEST_VAULT_NOTES_EVENTS_DIR / f"{note_file_id}.md"
        assert note_path.exists(), f"Vault note {note_path.name} not found."

        content = note_path.read_text()
        metadata_match = re.search(r"<!-- TEXTURA:_v1 (.*?) -->", content, re.DOTALL)
        assert metadata_match, f"Metadata comment not found in {note_path.name}"

        metadata_str = metadata_match.group(1)
        metadata = json.loads(metadata_str)

        if "shelf_id" in metadata and "shelf_score" in metadata:
            updated_notes_count += 1
            assert metadata["classification_scheme"] == ingest_scheme
            assert isinstance(metadata["shelf_id"], str)
            assert isinstance(metadata["shelf_score"], float)

            if original_filename == "doc1.txt":
                assert metadata["shelf_id"] == "category_A_cats"
            elif original_filename == "doc2.txt":
                assert metadata["shelf_id"] == "category_B_dogs"
            elif original_filename == "doc3.txt":
                assert metadata["shelf_id"] == "category_C_birds"

    assert updated_notes_count == len(doc_file_mapping), (
        f"Expected {len(doc_file_mapping)} updated notes, found {updated_notes_count}"
    )
