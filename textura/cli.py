import asyncio
import json
import os
from pathlib import Path

import click

from textura.agents.cluster_agent import ClusterAgent
from textura.classification.classifier import NearestAnchorClassifier
from textura.extraction.extractor_agent import ExtractorAgent
from textura.extraction.models import (  # Added EventV1, MysteryV1
    EventV1,
    ExtractionItem,
    MysteryV1,
)
from textura.ingestion.chunker import Chunker
from textura.ingestion.embedder import Embedder
from textura.ingestion.prefixer import Prefixer
from textura.ingestion.source_watcher import SourceWatcher
from textura.ingestion.vector_store import (
    FAISSVectorStore,  # Assuming FAISS for now
    get_vector_store,
)
from textura.logging.metacog import Metacog
from textura.logging.stats_collector import StatsCollector
from textura.vault.timeline_builder import TimelineBuilder  # Added
from textura.vault.vault_writer import VaultWriter  # Added


@click.group()
def textura_cli():
    """A CLI tool for managing textual data workflows."""
    pass


@textura_cli.command()
@click.option(
    "--workspace",
    default="textura_workspace",
    help="Path to the Textura workspace.",
    show_default=True,
)
def init(workspace: str):
    """Initializes a new Textura workspace."""
    workspace_path = Path(workspace).resolve()
    click.echo(f"Initializing Textura workspace at {workspace_path}")
    try:
        # Core directories
        dirs_to_create = [
            workspace_path,
            workspace_path / "config",
            workspace_path / "data" / "raw",
            workspace_path / "data" / "processed",
            workspace_path / "models",
            workspace_path / "pipelines",
            workspace_path / "notebooks",
            workspace_path / "logs",
            workspace_path / "index",
            workspace_path / "vault" / "notes" / "events",  # For VaultWriter
            workspace_path / "vault" / "notes" / "mysteries",  # For VaultWriter
            workspace_path / "vault" / "timelines",  # For TimelineBuilder
        ]
        for d in dirs_to_create:
            d.mkdir(parents=True, exist_ok=True)

        _ = SourceWatcher(
            source_dir=str(workspace_path), workspace_path=str(workspace_path)
        )

        click.echo(
            f"Workspace structure and manifest created successfully in {workspace_path}"
        )
    except OSError as e:
        click.echo(f"Error creating workspace directory structure: {e}", err=True)


@textura_cli.command()
@click.option(
    "--workspace",
    default="textura_workspace",
    help="Path to the Textura workspace.",
    show_default=True,
    required=True,
    type=click.Path(),
)
@click.option(
    "--source",
    help="Path to the source data directory or a single file to ingest.",
    required=True,
    type=click.Path(exists=True, file_okay=True, dir_okay=True, readable=True),
)
@click.option(
    "--task-prime",
    default=None,
    type=str,
    help="Optional classification scheme to prime text chunks for (e.g., 'dewey', 'lcc').",
    show_default=True,
)
def ingest(workspace: str, source: str, task_prime: str | None):
    """Ingests data from a source into the Textura workspace."""
    workspace_path = Path(workspace).resolve()
    source_path = Path(source).resolve()

    click.echo(
        f"Starting ingestion process for source: {source_path} into workspace: {workspace_path}"
    )

    if not workspace_path.exists() or not (workspace_path / "manifest.json").exists():
        click.echo(
            f"Error: Workspace '{workspace_path}' is not initialized or manifest.json is missing. Run 'textura init' first.",
            err=True,
        )
        return

    try:
        source_dir_for_watcher = (
            source_path.parent if source_path.is_file() else source_path
        )
        watcher = SourceWatcher(
            source_dir=str(source_dir_for_watcher), workspace_path=str(workspace_path)
        )

        if source_path.is_file():
            relative_file_path_str = str(
                source_path.relative_to(source_dir_for_watcher)
            )
            current_hash = watcher._file_hash(source_path)
            if watcher.ingested_files.get(relative_file_path_str) == current_hash:
                click.echo(
                    f"File '{source_path.name}' has already been ingested and is unchanged. Skipping."
                )
                files_to_process = []
            else:
                files_to_process = [source_path]
        else:
            files_to_process = watcher.get_new_files()

        if not files_to_process:
            click.echo("No new files to ingest.")
            return

        click.echo(f"Found {len(files_to_process)} new file(s) to ingest:")
        for f_idx, f_path in enumerate(files_to_process):
            click.echo(f"  [{f_idx + 1}/{len(files_to_process)}] {f_path.name}")

        chunker = Chunker()
        embedder = Embedder()
        vector_store = get_vector_store(workspace_path=str(workspace_path))
        backend = os.getenv("TEXTURA_VECTOR_BACKEND", "milvus").lower()

        processed_files_count = 0
        for file_path in files_to_process:
            click.echo(f"\nProcessing file: {file_path}...")

            text_chunks = chunker.chunk_file(file_path)
            if not text_chunks:
                click.echo(f"No text chunks generated for {file_path.name}. Skipping.")
                continue
            click.echo(f"  - Extracted {len(text_chunks)} chunk(s).")

            if task_prime:
                prefixer = Prefixer()
                original_chunk_count = len(text_chunks)
                primed_chunks = [
                    prefixer.prime_text(chunk, task_prime) for chunk in text_chunks
                ]
                # Filter out chunks that might have become empty if prime_text returned original on error AND original was empty
                # Though prime_text currently returns original for empty input, this is a safeguard.
                text_chunks = [chunk for chunk in primed_chunks if chunk]
                if len(text_chunks) < original_chunk_count:
                    click.echo(
                        f"  - Warning: Some chunks were removed after priming, possibly due to empty results for '{task_prime}' scheme."
                    )
                click.echo(
                    f"  - Primed {len(text_chunks)} chunk(s) for task: '{task_prime}'."
                )

            embeddings = asyncio.run(embedder.generate_embeddings(text_chunks))
            if not embeddings or len(embeddings) != len(text_chunks):
                click.echo(
                    f"Error generating embeddings for {file_path.name}. Skipping."
                )
                continue
            click.echo(f"  - Generated {len(embeddings)} embedding(s).")

            relative_path_for_doc_store = str(
                file_path.relative_to(source_dir_for_watcher)
            )
            vector_store.delete_by_source_file(relative_path_for_doc_store)
            if backend == "faiss":
                vector_store.add_embeddings(
                    text_chunks, embeddings, source_file=relative_path_for_doc_store
                )
            else:
                vector_store.add_texts(
                    text_chunks, source_file=relative_path_for_doc_store
                )
            click.echo("  - Added embeddings to vector store.")

            watcher.mark_as_ingested(file_path)
            click.echo(f"  - Marked '{file_path.name}' as ingested in manifest.")
            processed_files_count += 1

        if processed_files_count > 0:
            vector_store.save()
            click.echo(
                f"\nSuccessfully processed and ingested {processed_files_count} file(s)."
            )
            click.echo(
                f"Vector store index and document metadata saved in {vector_store.index_dir}"
            )
        else:
            click.echo("\nNo files were processed in this run.")

    except Exception as e:
        click.echo(
            f"An unexpected error occurred during the ingestion process: {e}", err=True
        )
        import traceback

        traceback.print_exc()


@textura_cli.command()
@click.option(
    "--workspace",
    default="textura_workspace",
    help="Path to the Textura workspace.",
    show_default=True,
    required=True,
    type=click.Path(exists=True),
)
@click.option(
    "--linkage",
    default="average",
    show_default=True,
    help="Linkage method for clustering.",
)
@click.option(
    "--distance-threshold",
    type=float,
    default=None,
    help="Distance threshold for clustering.",
)
@click.option(
    "--n-clusters", type=int, default=None, help="Number of clusters to form."
)
@click.option("--stats", is_flag=True, help="Print clustering statistics.")
def cluster(
    workspace: str,
    linkage: str,
    distance_threshold: float | None,
    n_clusters: int | None,
    stats: bool,
) -> None:
    """Cluster stored embeddings hierarchically."""
    workspace_path = Path(workspace).resolve()
    docs_path = workspace_path / "index" / "docs.jsonl"
    if not docs_path.exists():
        click.echo(
            f"Error: Document store '{docs_path}' not found. Run 'textura ingest' first.",
            err=True,
        )
        return

    vector_store = FAISSVectorStore(workspace_path=str(workspace_path))
    if vector_store.index is None or vector_store.index.ntotal == 0:
        click.echo("No embeddings found in vector store.", err=True)
        return

    embeddings = [
        vector_store.index.reconstruct(i) for i in range(vector_store.index.ntotal)
    ]

    agent = ClusterAgent(embeddings)
    clusters = agent.hierarchical(
        linkage_method=linkage,
        distance_threshold=distance_threshold,
        n_clusters=n_clusters,
    )

    cluster_map = {i: int(label) for i, label in enumerate(agent.labels)}
    cluster_map_path = workspace_path / "index" / "cluster_map.json"
    with open(cluster_map_path, "w") as f:
        json.dump(cluster_map, f)
    click.echo(f"Cluster map saved to {cluster_map_path}")

    # Update docs.jsonl with cluster_id for each document
    if vector_store.documents and agent.labels_ is not None:
        if len(agent.labels_) == vector_store.index.ntotal:
            updated_doc_count = 0
            for doc in vector_store.documents:
                doc_id = doc.get("id")
                embedding_index = doc.get("embedding_index")

                if doc_id is None or embedding_index is None:
                    click.echo(
                        f"Warning: Document with data {doc} is missing 'id' or 'embedding_index'. Skipping metadata update.",
                        err=True,
                    )
                    continue

                if 0 <= embedding_index < len(agent.labels_):
                    cluster_id = int(agent.labels_[embedding_index])
                    vector_store.update_metadata(
                        doc_id=doc_id, metadata_update={"cluster_id": cluster_id}
                    )
                    updated_doc_count += 1
                else:
                    click.echo(
                        f"Warning: Embedding index {embedding_index} for doc ID {doc_id} is out of bounds for cluster labels. Skipping.",
                        err=True,
                    )
            if updated_doc_count > 0:
                click.echo(
                    f"Successfully updated metadata for {updated_doc_count} documents in docs.jsonl with their cluster IDs."
                )
            else:
                click.echo(
                    "No documents were updated with cluster IDs. Check warnings if any."
                )
        else:
            click.echo(
                "Warning: Number of cluster labels does not match the number of embeddings in the index. Cannot update docs.jsonl.",
                err=True,
            )
    else:
        click.echo(
            "Warning: No documents loaded or no cluster labels generated. Cannot update docs.jsonl.",
            err=True,
        )

    if stats:
        sizes = [len(v) for v in clusters.values()]
        click.echo(f"Clusters: {len(clusters)}")
        if sizes:
            click.echo(f"Avg size: {sum(sizes) / len(sizes):.2f}")
            click.echo(f"Max size: {max(sizes)}")
            click.echo(f"Min size: {min(sizes)}")


@textura_cli.command()
@click.option(
    "--workspace",
    default="textura_workspace",
    help="Path to the Textura workspace.",
    show_default=True,
    required=True,
    type=click.Path(exists=True),
)
def extract(workspace: str):
    """Extracts structured data (Events, Mysteries) from ingested documents."""
    workspace_path = Path(workspace).resolve()
    click.echo(f"Starting extraction process for workspace: {workspace_path}")

    docs_jsonl_path = workspace_path / "index" / "docs.jsonl"
    if not docs_jsonl_path.exists():
        click.echo(
            f"Error: Document store 'docs.jsonl' not found in '{docs_jsonl_path.parent}'. "
            "Run 'textura ingest' first.",
            err=True,
        )
        return

    metacog_logger = Metacog(workspace_path=str(workspace_path))
    extractor_agent = ExtractorAgent(metacog_logger=metacog_logger)

    all_extractions: list[ExtractionItem] = []
    processed_doc_count = 0

    try:
        with open(docs_jsonl_path) as f:
            for line_num, line in enumerate(f):
                if not line.strip():
                    continue

                try:
                    doc_data = json.loads(line)
                    processed_doc_count += 1
                except json.JSONDecodeError as e:
                    click.echo(
                        f"Warning: Skipping malformed line {line_num + 1} in docs.jsonl: {e}",
                        err=True,
                    )
                    continue

                chunk_text = doc_data.get("text")
                chunk_id = str(doc_data.get("id", f"unknown_id_line_{line_num + 1}"))
                source_file = doc_data.get("source_file", "unknown_source")

                if not chunk_text:
                    click.echo(
                        f"Warning: Skipping document/chunk with ID '{chunk_id}' (line {line_num + 1}) due to missing 'text' field.",
                        err=True,
                    )
                    continue

                click.echo(
                    f"  Processing chunk ID: {chunk_id} (Source: {source_file})..."
                )

                validated_items = extractor_agent.extract_from_chunk(
                    chunk_text=chunk_text,
                    chunk_id=chunk_id,
                    source_file=source_file,
                )
                all_extractions.extend(validated_items)

        click.echo(
            f"\nProcessed {processed_doc_count} documents/chunks from docs.jsonl."
        )

        if not all_extractions:
            click.echo("No structured data items were extracted successfully.")
            return

        output_dir = workspace_path / "data" / "processed"
        output_dir.mkdir(parents=True, exist_ok=True)
        extractions_file_path = output_dir / "extractions.jsonl"

        with open(extractions_file_path, "w") as f_out:
            for item in all_extractions:
                f_out.write(
                    item.model_dump_json() + "\n"
                )  # model_dump_json includes file_id if set

        click.echo(f"Successfully extracted {len(all_extractions)} items.")
        click.echo(f"Validated extractions saved to: {extractions_file_path}")
        click.echo(
            f"Metacognitive logs for extraction saved in: {metacog_logger.log_file_path}"
        )

    except Exception as e:
        click.echo(
            f"An unexpected error occurred during the extraction process: {e}", err=True
        )
        import traceback

        traceback.print_exc()


@textura_cli.command()  # Changed from placeholder
@click.option(
    "--workspace",
    default="textura_workspace",
    help="Path to the Textura workspace.",
    show_default=True,
    required=True,
    type=click.Path(exists=True),
)
@click.option(
    "--stats",
    is_flag=True,
    help="Print a run statistics summary based on the metacog log.",
)
# Removed --pipeline option for now, as weave is specific to extractions -> vault
def weave(workspace: str, stats: bool):  # Renamed pipeline arg
    """Processes extractions, writes them to the vault, and builds timelines."""
    workspace_path = Path(workspace).resolve()
    click.echo(f"Starting weave process for workspace: {workspace_path}")

    extractions_jsonl_path = workspace_path / "data" / "processed" / "extractions.jsonl"
    if not extractions_jsonl_path.exists():
        click.echo(
            f"Error: Extractions file '{extractions_jsonl_path}' not found. "
            "Run 'textura extract' first.",
            err=True,
        )
        return

    vault_writer = VaultWriter(workspace_path=str(workspace_path))

    all_events: list[EventV1] = []
    all_mysteries: list[MysteryV1] = []  # Though not used by timeline builder yet

    processed_extractions_count = 0
    written_to_vault_count = 0

    try:
        with open(extractions_jsonl_path) as f:
            for line_num, line in enumerate(f):
                if not line.strip():
                    continue

                try:
                    extraction_data = json.loads(line)
                    processed_extractions_count += 1
                except json.JSONDecodeError as e:
                    click.echo(
                        f"Warning: Skipping malformed line {line_num + 1} in {extractions_jsonl_path}: {e}",
                        err=True,
                    )
                    continue

                # Determine if it's an Event or Mystery based on fields (Pydantic doesn't store the original type name in JSON by default)
                # A more robust way would be to have ExtractorAgent add a 'model_type': 'EventV1' field.
                # For now, we check for unique fields like 'description' for Event, 'question' for Mystery.

                item_processed = False
                if (
                    "description" in extraction_data and "timestamp" in extraction_data
                ):  # Likely EventV1
                    try:
                        event = EventV1(**extraction_data)
                        # Capture the file_id returned by vault_writer
                        _, event.file_id = vault_writer.write_event(event)
                        all_events.append(event)
                        written_to_vault_count += 1
                        item_processed = True
                    except Exception as e:  # Catch Pydantic validation or other errors
                        click.echo(
                            f"Error processing potential EventV1 object (line {line_num + 1}): {e}\nData: {extraction_data}",
                            err=True,
                        )

                elif (
                    "question" in extraction_data and "context" in extraction_data
                ):  # Likely MysteryV1
                    try:
                        mystery = MysteryV1(**extraction_data)
                        _, mystery.file_id = vault_writer.write_mystery(mystery)
                        all_mysteries.append(mystery)
                        written_to_vault_count += 1
                        item_processed = True
                    except Exception as e:
                        click.echo(
                            f"Error processing potential MysteryV1 object (line {line_num + 1}): {e}\nData: {extraction_data}",
                            err=True,
                        )

                if not item_processed:
                    click.echo(
                        f"Warning: Could not determine type for extraction on line {line_num + 1}. Data: {extraction_data}",
                        err=True,
                    )

        click.echo(
            f"\nProcessed {processed_extractions_count} extractions from '{extractions_jsonl_path}'."
        )
        click.echo(
            f"Wrote {written_to_vault_count} items to the vault at '{vault_writer.vault_path}'."
        )

        if not all_events:
            click.echo("No events found to build timelines.")
        else:
            click.echo(f"Building timelines from {len(all_events)} events...")
            timeline_builder = TimelineBuilder(
                workspace_path=str(workspace_path), events=all_events
            )
            timeline_builder.build_timelines()
            click.echo("Timeline building complete.")

        if stats:
            collector = StatsCollector(workspace_path=str(workspace_path))
            run_stats = collector.collect()
            summary = collector.format_summary(run_stats)
            summary += (
                f"\nMysteries Written: {len(all_mysteries)}"
                f"\nNotes Created: {written_to_vault_count}"
            )
            click.echo(summary)

        click.echo("\nWeave process finished.")

    except Exception as e:
        click.echo(
            f"An unexpected error occurred during the weave process: {e}", err=True
        )
        import traceback

        traceback.print_exc()


@textura_cli.command()
@click.option(
    "--workspace",
    default="textura_workspace",
    help="Path to the Textura workspace.",
    show_default=True,
    required=True,
    type=click.Path(exists=True),
)
@click.option(
    "--scheme",
    help="Classification scheme to use (e.g., 'dewey', 'lcc').",
    required=True,
    type=str,
)
@click.option(
    "--anchors-file",
    help="Path to the JSON file containing anchor vectors for the scheme.",
    required=True,
    type=click.Path(exists=True, readable=True, dir_okay=False),
)
def classify(workspace: str, scheme: str, anchors_file: str):
    """Classifies documents in the workspace using a given scheme and anchor vectors."""
    workspace_path = Path(workspace).resolve()
    anchors_file_path = Path(anchors_file).resolve()
    click.echo(
        f"Starting classification for workspace: {workspace_path} using scheme: '{scheme}'"
    )
    click.echo(f"Loading anchor vectors from: {anchors_file_path}")

    try:
        # Initialize classifier and load anchors
        classifier = NearestAnchorClassifier()
        classifier.load_anchors_from_file(anchors_file_path)

        if classifier.anchor_matrix is None or classifier.anchor_matrix.size == 0:
            click.echo(
                f"Error: No anchor vectors loaded for scheme '{scheme}'. Please check the anchors file: {anchors_file_path}",
                err=True,
            )
            return

        # Load vector store (FAISS specific for now)
        # TODO: Generalize for other vector stores if needed
        vector_store = FAISSVectorStore(workspace_path=str(workspace_path))
        if vector_store.index is None or vector_store.index.ntotal == 0:
            click.echo(
                "Error: Vector store is empty or not loaded. Run 'textura ingest' first.",
                err=True,
            )
            return

        if not vector_store.documents:
            click.echo(
                "Error: No document metadata found in the vector store (docs.jsonl might be empty or missing).",
                err=True,
            )
            return

        click.echo(
            f"Found {vector_store.index.ntotal} embeddings and {len(vector_store.documents)} document metadata entries."
        )

        vault_writer = VaultWriter(workspace_path=str(workspace_path))
        updated_docs_count = 0
        updated_notes_count = 0

        for doc_idx, doc_metadata in enumerate(vector_store.documents):
            click.echo(
                f"  Processing document {doc_idx + 1}/{len(vector_store.documents)}: ID {doc_metadata.get('id')} from {doc_metadata.get('source_file')}..."
            )

            embedding_index = doc_metadata.get("embedding_index")
            if embedding_index is None or not (
                0 <= embedding_index < vector_store.index.ntotal
            ):
                click.echo(
                    f"    Warning: Document ID {doc_metadata.get('id')} has invalid or missing 'embedding_index'. Skipping.",
                    err=True,
                )
                continue

            try:
                embedding = vector_store.index.reconstruct(embedding_index)
            except Exception as e:
                click.echo(
                    f"    Warning: Could not reconstruct embedding for index {embedding_index} (Doc ID {doc_metadata.get('id')}). Error: {e}. Skipping.",
                    err=True,
                )
                continue

            shelf_id, shelf_score = classifier.classify(embedding)

            if shelf_id is not None and shelf_score is not None:
                click.echo(
                    f"    Classified as: shelf_id='{shelf_id}', shelf_score={shelf_score:.4f}"
                )

                # Update metadata in vector_store (docs.jsonl)
                update_payload = {
                    "shelf_id": shelf_id,
                    "shelf_score": shelf_score,
                    "classification_scheme": scheme,
                }
                vector_store.update_metadata(doc_metadata.get("id"), update_payload)
                updated_docs_count += 1

                note_file_id = doc_metadata.get(
                    "file_id"
                )  # This field needs to be populated by another process (e.g., weave)

                if note_file_id:
                    possible_note_path = None
                    if note_file_id.startswith("event_"):
                        possible_note_path = (
                            vault_writer.events_path / f"{note_file_id}.md"
                        )
                    elif note_file_id.startswith("mystery_"):
                        possible_note_path = (
                            vault_writer.mysteries_path / f"{note_file_id}.md"
                        )

                    if possible_note_path and possible_note_path.exists():
                        note_metadata_update = {
                            "shelf_id": shelf_id,
                            "shelf_score": shelf_score,
                            "classification_scheme": scheme,
                        }
                        vault_writer.update_note_metadata(
                            possible_note_path, note_metadata_update
                        )
                        click.echo(
                            f"    Updated metadata for vault note: {possible_note_path.name}"
                        )
                        updated_notes_count += 1
                    elif note_file_id:
                        click.echo(
                            f"    Warning: Vault note for file_id '{note_file_id}' not found or type unknown. Skipping vault note update for this document.",
                            err=True,
                        )
                else:
                    click.echo(
                        f"    Warning: 'file_id' not found in document metadata for Doc ID {doc_metadata.get('id')}. Skipping vault note update.",
                        err=True,
                    )

            elif (
                shelf_id is None
            ):  # Only shelf_id being None is enough to indicate classification failure for this item
                click.echo(
                    f"    Warning: Could not classify document ID {doc_metadata.get('id')}. Classifier returned no result.",
                    err=True,
                )

        click.echo(f"\nClassification complete for scheme '{scheme}'.")
        click.echo(
            f"Updated metadata for {updated_docs_count} documents in the vector store."
        )
        click.echo(
            f"Updated metadata for {updated_notes_count} Markdown notes in the vault."
        )

        # Important: Save the changes made to docs.jsonl by FAISSVectorStore
        vector_store.save_documents()
        click.echo("Document metadata changes saved.")

    except FileNotFoundError as e:
        click.echo(f"Error: {e}", err=True)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
    except Exception as e:
        click.echo(f"An unexpected error occurred during classification: {e}", err=True)
        import traceback

        traceback.print_exc()


def main():
    """Main entry point for the textura CLI."""
    textura_cli()


if __name__ == "__main__":
    main()
