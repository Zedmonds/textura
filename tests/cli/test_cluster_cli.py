import json
import tempfile
from pathlib import Path

from click.testing import CliRunner

from textura.cli import textura_cli


def test_cluster_command_updates_docs_jsonl():
    runner = CliRunner()
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace_path = Path(tmpdir) / "test_ws"

        # 1. Init
        result_init = runner.invoke(
            textura_cli, ["init", "--workspace", str(workspace_path)]
        )
        assert result_init.exit_code == 0, f"init failed: {result_init.output}"

        # 2. Create sample data
        source_data_path = workspace_path / "source_data"
        source_data_path.mkdir()
        (source_data_path / "doc1.txt").write_text(
            "Apples are red or green. They are fruits."
        )
        (source_data_path / "doc2.txt").write_text(
            "Bananas are yellow and curved. They are also fruits."
        )
        # Add a third doc to make clustering more meaningful, potentially different
        # enough
        (source_data_path / "doc3.txt").write_text(
            "Carrots are orange and grow underground. They are vegetables."
        )

        # 3. Ingest
        # Ensure FAISS is used as it's the backend modified for cluster_id in
        # docs.jsonl
        env_vars = {"TEXTURA_VECTOR_BACKEND": "faiss"}
        result_ingest = runner.invoke(
            textura_cli,
            [
                "ingest",
                "--workspace",
                str(workspace_path),
                "--source",
                str(source_data_path),
            ],
            env=env_vars,
        )  # Pass env to CliRunner for this specific invoke
        assert result_ingest.exit_code == 0, f"ingest failed: {result_ingest.output}"

        docs_jsonl_path = workspace_path / "index" / "docs.jsonl"
        assert docs_jsonl_path.exists(), "docs.jsonl was not created by ingest"

        initial_docs = []
        if docs_jsonl_path.exists():
            with open(docs_jsonl_path) as f:
                for line in f:
                    if line.strip():
                        doc_item = json.loads(line)
                        # Ensure 'id' and 'embedding_index' are present from ingest
                        assert "id" in doc_item, (
                            f"Ingested doc missing 'id': {doc_item}"
                        )
                        assert "embedding_index" in doc_item, (
                            f"Ingested doc missing 'embedding_index': {doc_item}"
                        )
                        initial_docs.append(doc_item)

        num_initial_docs = len(initial_docs)
        assert num_initial_docs > 0, (
            "Ingest command did not produce any documents in docs.jsonl"
        )

        # 4. Cluster
        # Request 2 clusters for 3 documents to test grouping
        num_clusters_to_request = min(num_initial_docs, 2)
        if num_initial_docs > 0 and num_clusters_to_request == 0:
            num_clusters_to_request = 1

        result_cluster = runner.invoke(
            textura_cli,
            [
                "cluster",
                "--workspace",
                str(workspace_path),
                "--n-clusters",
                str(num_clusters_to_request),
            ],
            env=env_vars,
        )  # Pass env to CliRunner for this specific invoke
        assert result_cluster.exit_code == 0, f"cluster failed: {result_cluster.output}"

        # 5. Verify docs.jsonl
        assert docs_jsonl_path.exists()
        updated_docs_count = 0
        found_cluster_ids_in_docs = set()
        with open(docs_jsonl_path) as f:
            for line in f:
                if not line.strip():
                    continue
                doc_data = json.loads(line)
                doc_id = doc_data.get("id")
                assert "cluster_id" in doc_data, (
                    f"cluster_id missing in doc ID {doc_id}"
                )
                assert isinstance(doc_data["cluster_id"], int), (
                    f"cluster_id not an int in doc ID {doc_id}"
                )
                found_cluster_ids_in_docs.add(doc_data["cluster_id"])
                updated_docs_count += 1
        assert updated_docs_count == num_initial_docs, (
            "Number of docs in docs.jsonl changed or parsing failed"
        )

        # 6. Verify cluster_map.json
        cluster_map_path = workspace_path / "index" / "cluster_map.json"
        assert cluster_map_path.exists(), "cluster_map.json was not created"
        with open(cluster_map_path) as f:
            cluster_map_data = json.load(f)
        assert isinstance(cluster_map_data, dict)

        map_labels = set(cluster_map_data.values())

        # All cluster_ids assigned in docs.jsonl must be valid labels from cluster_map
        assert found_cluster_ids_in_docs.issubset(map_labels), (
            f"Cluster IDs in docs {found_cluster_ids_in_docs} not a subset of "
            f"map labels {map_labels}"
        )

        # Check properties of cluster_map labels
        # If actual number of embeddings is less than requested clusters,
        # faiss/sklearn might return fewer clusters.
        # So, number of unique labels should be <= num_clusters_to_request
        assert len(map_labels) > 0, "cluster_map.json contains no cluster labels"
        assert len(map_labels) <= num_clusters_to_request, (
            f"More unique labels in map ({len(map_labels)}) than requested "
            f"clusters ({num_clusters_to_request})"
        )

        for label in map_labels:
            assert 0 <= label < num_clusters_to_request, (
                f"Invalid label {label} in cluster_map for "
                f"{num_clusters_to_request} requested clusters"
            )

        # Ensure all embedding indices from docs.jsonl are keys in cluster_map.json
        # and their assigned cluster_id matches
        for doc in initial_docs:
            embedding_idx_str = str(doc["embedding_index"])
            doc_id = doc["id"]
            assert embedding_idx_str in cluster_map_data, (
                f"Embedding index {embedding_idx_str} from doc ID {doc_id} "
                "not in cluster_map.json"
            )
            # The cluster_id in docs.jsonl is derived from
            # agent.labels_[embedding_index]
            # The cluster_map_data key is embedding_index, value is the label.
            # So, doc["cluster_id"] should be equal to
            # cluster_map_data[str(doc["embedding_index"])]
            assert doc["cluster_id"] == cluster_map_data[embedding_idx_str], (
                f"Mismatch for doc ID {doc_id}: docs.jsonl cluster_id "
                f"{doc['cluster_id']} vs cluster_map "
                f"{cluster_map_data[embedding_idx_str]}"
            )

        print(f"Test test_cluster_command_updates_docs_jsonl PASSED in {tmpdir}")
