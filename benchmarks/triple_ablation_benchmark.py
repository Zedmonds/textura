import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np  # For dummy anchor embeddings

# --- Configuration ---
BENCHMARK_WORKSPACE_DIR = Path(__file__).parent / "_benchmark_workspace"
BASE_SOURCE_DATA_DIR = BENCHMARK_WORKSPACE_DIR / "base_source_data"
CONFIG_DIR = BENCHMARK_WORKSPACE_DIR / "config"
ANCHORS_FILE = CONFIG_DIR / "benchmark_anchors.json"

# Define a small corpus with known categories for MAP@1 calculation
# Format: { "filename": ("content", "true_category_label") }
GOLDEN_CORPUS = {
    "doc_A1.txt": (
        "This document is about domestic cats and their common behaviors.",
        "animals_domestic",
    ),
    "doc_A2.txt": (
        "Exploring the life of wild tigers in India.",
        "animals_wild",
    ),
    "doc_B1.txt": (
        "An introduction to Python programming language.",
        "computing_software",
    ),
    "doc_B2.txt": (
        "Understanding machine learning algorithms.",
        "computing_ai",
    ),
    "doc_C1.txt": (
        "A history of ancient Rome.",
        "history_ancient",
    ),
    "doc_C2.txt": (
        "The French Revolution and its consequences.",
        "history_modern",
    ),
}

# Define anchor vectors for the categories. Dimension must match embedder.
# Using dim=384 for 'BAAI/bge-small-en-v1.5'
EMBEDDING_DIM = 384
ANCHOR_VECTORS = {
    "animals_domestic": (np.array([1.0] + [0.0] * (EMBEDDING_DIM - 1))).tolist(),
    "animals_wild": (np.array([0.0, 1.0] + [0.0] * (EMBEDDING_DIM - 2))).tolist(),
    "computing_software": (
        np.array([0.0, 0.0, 1.0] + [0.0] * (EMBEDDING_DIM - 3))
    ).tolist(),
    "computing_ai": (
        np.array([0.0, 0.0, 0.0, 1.0] + [0.0] * (EMBEDDING_DIM - 4))
    ).tolist(),
    "history_ancient": (
        np.array([0.0, 0.0, 0.0, 0.0, 1.0] + [0.0] * (EMBEDDING_DIM - 5))
    ).tolist(),
    "history_modern": (
        np.array([0.0, 0.0, 0.0, 0.0, 0.0, 1.0] + [0.0] * (EMBEDDING_DIM - 6))
    ).tolist(),
}
CLASSIFICATION_SCHEME = "benchmark_scheme"


# Helper function to run CLI commands
def run_textura_cli(command_args: list[str], cwd=None) -> subprocess.CompletedProcess:
    base_command = [sys.executable, "-m", "textura.cli"]
    full_command = base_command + command_args
    print(f"Running command: {' '.join(full_command)}")
    env = os.environ.copy()
    # Ensure textura module can be found if script is run from elsewhere
    project_root = str(Path(__file__).parent.parent)
    python_path = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{project_root}{os.pathsep}{python_path}"
    print(f"Using PYTHONPATH: {env['PYTHONPATH']}")
    return subprocess.run(
        full_command, capture_output=True, text=True, check=False, cwd=cwd, env=env
    )


def setup_base_environment():
    if BENCHMARK_WORKSPACE_DIR.exists():
        shutil.rmtree(BENCHMARK_WORKSPACE_DIR)
    BENCHMARK_WORKSPACE_DIR.mkdir(parents=True)
    BASE_SOURCE_DATA_DIR.mkdir(parents=True)
    CONFIG_DIR.mkdir(parents=True)

    for filename, (content, _) in GOLDEN_CORPUS.items():
        (BASE_SOURCE_DATA_DIR / filename).write_text(content)

    with open(ANCHORS_FILE, "w") as f:
        json.dump(ANCHOR_VECTORS, f)


def setup_workspace(workspace_name: str, source_data_dir: Path):
    ws_path = BENCHMARK_WORKSPACE_DIR / workspace_name
    if ws_path.exists():
        shutil.rmtree(ws_path)
    ws_path.mkdir()

    # Copy source files for this workspace run
    current_source_dir = ws_path / "source_data"
    shutil.copytree(source_data_dir, current_source_dir)

    init_result = run_textura_cli(["--workspace", str(ws_path), "init"])
    if init_result.returncode != 0:
        err_msg = (
            f"ERROR: Workspace init failed for {workspace_name}: {init_result.stderr}"
        )
        print(err_msg)
        # Optionally, raise an exception or handle more gracefully
        raise Exception(err_msg)
    return ws_path, current_source_dir


def calculate_map_at_1(docs_jsonl_path: Path, true_labels_map: dict) -> float:
    if not docs_jsonl_path.exists():
        print(f"Error: {docs_jsonl_path} not found for MAP@1 calculation.")
        return 0.0

    correct_predictions = 0
    total_predictions = 0

    processed_original_files = set()

    with open(docs_jsonl_path, "r") as f:
        for line in f:
            try:
                if not line.strip():
                    continue
                data = json.loads(line)
                original_file = data.get("source_file")

                if not original_file or original_file not in true_labels_map:
                    continue

                if original_file in processed_original_files:
                    continue

                predicted_shelf_id = data.get("shelf_id")
                true_shelf_id = true_labels_map.get(original_file)

                if predicted_shelf_id and true_shelf_id:
                    total_predictions += 1
                    processed_original_files.add(original_file)
                    if predicted_shelf_id == true_shelf_id:
                        correct_predictions += 1
            except json.JSONDecodeError:
                print(
                    f"Warning: Could not decode JSON line from {docs_jsonl_path}: "
                    f"'{line.strip()}'"
                )
                continue

    if total_predictions == 0:
        print(
            f"Warning: No predictions found in {docs_jsonl_path} matching golden "
            "corpus files."
        )
        return 0.0
    return correct_predictions / total_predictions


def main():
    print("Starting Triple-Ablation Benchmark...")
    setup_base_environment()

    true_labels_map = {fname: label for fname, (_, label) in GOLDEN_CORPUS.items()}
    results = {}

    # --- Workspace A: No Priming (Generic) ---
    print("\n--- Running Workspace A: No Priming ---")
    try:
        ws_A_path, source_A_path = setup_workspace("workspace_A", BASE_SOURCE_DATA_DIR)
        cmd_ingest_A = [
            "--workspace",
            str(ws_A_path),
            "ingest",
            "--source",
            str(source_A_path),
        ]
        ingest_A_res = run_textura_cli(cmd_ingest_A)
        if ingest_A_res.returncode != 0:
            print(
                f"Workspace A Ingest failed: {ingest_A_res.stdout}\n"
                f"{ingest_A_res.stderr}"
            )
        else:
            cmd_classify_A = [
                "--workspace",
                str(ws_A_path),
                "classify",
                "--scheme",
                CLASSIFICATION_SCHEME,
                "--anchors-file",
                str(ANCHORS_FILE),
            ]
            classify_A_res = run_textura_cli(cmd_classify_A)
            if classify_A_res.returncode != 0:
                print(
                    f"Workspace A Classify failed: {classify_A_res.stdout}\n"
                    f"{classify_A_res.stderr}"
                )
            else:
                map1_A = calculate_map_at_1(
                    ws_A_path / "index" / "docs.jsonl", true_labels_map
                )
                results["A_NoPriming_MAP@1"] = map1_A
                print(f"Workspace A (No Priming) MAP@1: {map1_A:.4f}")
    except Exception as e:
        print(f"ERROR during Workspace A execution: {e}")

    # --- Workspace B: Hard-Label Priming ---
    print("\n--- Running Workspace B: Hard-Label Priming ---")
    try:
        hard_label_source_dir = BENCHMARK_WORKSPACE_DIR / "hard_label_source_data"
        if hard_label_source_dir.exists():
            shutil.rmtree(hard_label_source_dir)
        hard_label_source_dir.mkdir()

        for filename, (content, label) in GOLDEN_CORPUS.items():
            primed_content = f"Category: {label}. Text: {content}"
            (hard_label_source_dir / filename).write_text(primed_content)

        ws_B_path, source_B_path = setup_workspace("workspace_B", hard_label_source_dir)
        cmd_ingest_B = [
            "--workspace",
            str(ws_B_path),
            "ingest",
            "--source",
            str(source_B_path),
        ]
        ingest_B_res = run_textura_cli(cmd_ingest_B)
        if ingest_B_res.returncode != 0:
            print(
                f"Workspace B Ingest failed: {ingest_B_res.stdout}\n"
                f"{ingest_B_res.stderr}"
            )
        else:
            cmd_classify_B = [
                "--workspace",
                str(ws_B_path),
                "classify",
                "--scheme",
                CLASSIFICATION_SCHEME,
                "--anchors-file",
                str(ANCHORS_FILE),
            ]
            classify_B_res = run_textura_cli(cmd_classify_B)
            if classify_B_res.returncode != 0:
                print(
                    f"Workspace B Classify failed: {classify_B_res.stdout}\n"
                    f"{classify_B_res.stderr}"
                )
            else:
                map1_B = calculate_map_at_1(
                    ws_B_path / "index" / "docs.jsonl", true_labels_map
                )
                results["B_HardLabel_MAP@1"] = map1_B
                print(f"Workspace B (Hard-Label Priming) MAP@1: {map1_B:.4f}")
    except Exception as e:
        print(f"ERROR during Workspace B execution: {e}")

    # --- Workspace C: Task-Aware Priming ---
    print("\n--- Running Workspace C: Task-Aware Priming ---")
    try:
        ws_C_path, source_C_path = setup_workspace("workspace_C", BASE_SOURCE_DATA_DIR)
        cmd_ingest_C = [
            "--workspace",
            str(ws_C_path),
            "ingest",
            "--source",
            str(source_C_path),
            "--task-prime",
            CLASSIFICATION_SCHEME,
        ]
        ingest_C_res = run_textura_cli(cmd_ingest_C)
        if ingest_C_res.returncode != 0:
            print(
                f"Workspace C Ingest failed: {ingest_C_res.stdout}\n"
                f"{ingest_C_res.stderr}"
            )
        else:
            cmd_classify_C = [
                "--workspace",
                str(ws_C_path),
                "classify",
                "--scheme",
                CLASSIFICATION_SCHEME,
                "--anchors-file",
                str(ANCHORS_FILE),
            ]
            classify_C_res = run_textura_cli(cmd_classify_C)
            if classify_C_res.returncode != 0:
                print(
                    f"Workspace C Classify failed: {classify_C_res.stdout}\n"
                    f"{classify_C_res.stderr}"
                )
            else:
                map1_C = calculate_map_at_1(
                    ws_C_path / "index" / "docs.jsonl", true_labels_map
                )
                results["C_TaskAware_MAP@1"] = map1_C
                print(f"Workspace C (Task-Aware Priming) MAP@1: {map1_C:.4f}")
    except Exception as e:
        print(f"ERROR during Workspace C execution: {e}")

    print("\n--- Benchmark Summary ---")
    if not results:
        print(
            "No results were generated, likely due to errors during workspace "
            "processing."
        )
    for key, value in results.items():
        print(f"{key}: {value:.4f}")

    if "C_TaskAware_MAP@1" in results and "A_NoPriming_MAP@1" in results:
        if results["C_TaskAware_MAP@1"] >= results["A_NoPriming_MAP@1"]:
            print("Assertion PASSED: Task-Aware priming MAP@1 >= No Priming MAP@1")
        else:
            print("Assertion FAILED: Task-Aware priming MAP@1 < No Priming MAP@1")

    print("\nBenchmark finished.")
    results_file_path = BENCHMARK_WORKSPACE_DIR / "benchmark_results.json"
    try:
        with open(results_file_path, "w") as f:
            json.dump(results, f, indent=2)
        print(f"Benchmark results saved to {results_file_path}")
    except Exception as e:
        print(f"Error saving benchmark results: {e}")


if __name__ == "__main__":
    main()
