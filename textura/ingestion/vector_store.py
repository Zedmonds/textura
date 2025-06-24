import json
import os
from pathlib import Path
from typing import Any

import faiss
import numpy as np

try:  # Optional dependency
    from llama_index.core import Document, VectorStoreIndex
    from llama_index.vector_stores.milvus import MilvusVectorStore as LlamaMilvusStore
except Exception:  # pragma: no cover - optional
    Document = VectorStoreIndex = LlamaMilvusStore = None


class FAISSVectorStore:
    """
    Manages a FAISS index for vector storage and retrieval, along with
    associated document metadata.
    """

    def __init__(self, workspace_path: str, index_subdirectory: str = "index"):
        self.workspace_path = Path(workspace_path)
        self.index_dir = self.workspace_path / index_subdirectory
        self.index_dir.mkdir(parents=True, exist_ok=True)

        self.index_file = self.index_dir / "faiss.index"
        self.docs_file = self.index_dir / "docs.jsonl"

        self.index: faiss.Index | None = None
        self.documents: list[dict[str, Any]] = []  # Stores metadata and original text
        self._next_doc_id: int = 0

        self._load_if_exists()

    def _load_if_exists(self):
        """Loads the index and documents if they exist on disk."""
        if self.index_file.exists():
            try:
                self.index = faiss.read_index(str(self.index_file))
                print(
                    f"FAISS index loaded from {self.index_file}. Index size: {self.index.ntotal if self.index else 0}"
                )
            except Exception as e:
                print(
                    f"Error loading FAISS index: {e}. A new index will be created if data is added."
                )
                self.index = None  # Ensure index is None if loading failed

        if self.docs_file.exists():
            try:
                with open(self.docs_file) as f:
                    for line in f:
                        self.documents.append(json.loads(line))
                self._next_doc_id = len(self.documents)
                print(
                    f"Document metadata loaded from {self.docs_file}. Number of documents: {len(self.documents)}"
                )
            except Exception as e:
                print(
                    f"Error loading document metadata: {e}. Document store will be considered empty."
                )
                self.documents = []
                self._next_doc_id = 0

        if self.index is not None and self.index.ntotal != len(self.documents):
            print(
                f"Warning: FAISS index size ({self.index.ntotal if self.index else 0}) "
                f"does not match document store size ({len(self.documents)}). "
                "This might indicate corruption or an interrupted save. Consider re-indexing."
            )
            # Decide on a recovery strategy: e.g., rebuild index, clear documents, or flag as corrupted.
            # For now, we'll allow it but a more robust solution might be needed.

    def add_embeddings(
        self, text_chunks: list[str], embeddings: list[np.ndarray], source_file: str
    ):
        """
        Adds embeddings and their corresponding text chunks to the store.

        Args:
            text_chunks: List of original text chunks.
            embeddings: List of numpy array embeddings for the chunks.
            source_file: The name of the file from which these chunks originated.

        """
        if not embeddings or len(text_chunks) != len(embeddings):
            print(
                "Error: Embeddings list is empty or does not match text_chunks length."
            )
            return

        embeddings_np = np.array(embeddings, dtype=np.float32)
        if embeddings_np.ndim == 1:  # Single embedding
            embeddings_np = np.expand_dims(embeddings_np, axis=0)

        if self.index is None:
            dimension = embeddings_np.shape[1]
            # Using IndexFlatL2 as a basic, widely compatible index type.
            # For larger datasets, more complex factories like "IDMap,Flat" or "IDMap,IVFxxx,Flat" might be better.
            self.index = faiss.IndexFlatL2(dimension)
            print(f"Created new FAISS index with dimension {dimension}.")

        self.index.add(embeddings_np)

        for i, text_chunk in enumerate(text_chunks):
            doc_metadata = {
                "id": self._next_doc_id,
                "text": text_chunk,
                "source_file": source_file,
                "embedding_index": self.index.ntotal
                - len(embeddings)
                + i,  # FAISS index of this chunk
            }
            self.documents.append(doc_metadata)
            self._next_doc_id += 1

        print(
            f"Added {len(embeddings)} embeddings. Index size: {self.index.ntotal}. Documents count: {len(self.documents)}"
        )

    def save_index(self):
        """Saves the FAISS index to disk."""
        if self.index is not None:
            try:
                faiss.write_index(self.index, str(self.index_file))
                print(f"FAISS index saved to {self.index_file}")
            except Exception as e:
                print(f"Error saving FAISS index: {e}")
        else:
            print("No FAISS index to save.")

    def save_documents(self):
        """Saves the document metadata to disk."""
        try:
            with open(self.docs_file, "w") as f:
                for doc in self.documents:
                    f.write(json.dumps(doc) + "\n")
            print(f"Document metadata saved to {self.docs_file}")
        except Exception as e:
            print(f"Error saving document metadata: {e}")

    def save(self):
        """Saves the FAISS index and document metadata to disk."""
        self.save_index()
        self.save_documents()

    def delete_by_doc_id(self, doc_id: int) -> None:
        """Remove a document and its embedding by document ID."""
        if self.index is None:
            return

        doc_to_delete = next((d for d in self.documents if d.get("id") == doc_id), None)
        if doc_to_delete is None:
            return

        del_index = doc_to_delete.get("embedding_index")
        embeddings = [
            self.index.reconstruct(i)
            for i in range(self.index.ntotal)
            if i != del_index
        ]

        self.documents = [d for d in self.documents if d.get("id") != doc_id]
        self._next_doc_id = len(self.documents)

        if embeddings:
            dimension = embeddings[0].shape[0]
            self.index = faiss.IndexFlatL2(dimension)
            self.index.add(np.array(embeddings, dtype=np.float32))
            for i, doc in enumerate(self.documents):
                doc["embedding_index"] = i
        else:
            self.index = None

        self.save()

    def delete_by_source_file(self, source_file: str) -> None:
        """Remove all documents belonging to a given source file."""
        doc_ids = [
            d["id"] for d in self.documents if d.get("source_file") == source_file
        ]
        for did in doc_ids:
            self.delete_by_doc_id(did)

    def update_metadata(self, doc_id: int, metadata_update: dict):
        """
        Updates the metadata of a specific document.

        Args:
            doc_id: The ID of the document to update.
            metadata_update: A dictionary containing the metadata keys and values to update.
        """
        doc_found = False
        for doc in self.documents:
            if doc.get("id") == doc_id:
                doc.update(metadata_update)
                doc_found = True
                break

        if doc_found:
            self.save_documents()
            print(f"Metadata updated for document ID {doc_id} and changes saved.")
        else:
            print(f"Document with ID {doc_id} not found. No metadata updated.")

    def search(self, query_embedding: np.ndarray, k: int = 5) -> list[dict[str, Any]]:
        """
        Searches the index for the k nearest neighbors to the query_embedding.

        Args:
            query_embedding: A numpy array representing the query embedding.
            k: The number of nearest neighbors to retrieve.

        Returns:
            A list of document metadata for the nearest neighbors.

        """
        if self.index is None or self.index.ntotal == 0:
            print("Index is empty or not initialized.")
            return []

        if query_embedding.ndim == 1:
            query_embedding = np.expand_dims(query_embedding, axis=0)

        distances, indices = self.index.search(query_embedding.astype(np.float32), k)

        results = []
        for i in range(indices.shape[1]):
            idx = indices[0][i]
            if 0 <= idx < len(self.documents):
                # Find the document corresponding to the FAISS index ID.
                # This assumes FAISS index IDs correspond to the order in self.documents
                # IF using IDMap, this lookup would be different.
                # For IndexFlatL2, the indices returned are direct row numbers.
                doc = next(
                    (d for d in self.documents if d.get("embedding_index") == idx), None
                )
                if doc:
                    results.append({**doc, "distance": float(distances[0][i])})
                else:
                    # This case should ideally not happen if using IndexFlatL2 and documents are added sequentially
                    print(f"Warning: No document found for FAISS index {idx}")
            else:
                print(f"Warning: Invalid index {idx} from FAISS search results.")
        return results


class MilvusVectorStoreWrapper:
    """Wrapper around LlamaIndex's MilvusVectorStore."""

    def __init__(
        self,
        collection_name: str = "textura",
        host: str = "localhost",
        port: str = "19530",
    ) -> None:
        if LlamaMilvusStore is None:
            raise ImportError("Milvus dependencies are not installed")
        self._store = LlamaMilvusStore(
            collection_name=collection_name, host=host, port=port
        )
        self._index = VectorStoreIndex.from_vector_store(self._store)
        self.index_dir = Path(collection_name)

    def add_texts(self, text_chunks: list[str], source_file: str) -> None:
        docs = [
            Document(text=txt, metadata={"source_file": source_file})
            for txt in text_chunks
        ]
        self._index.insert_documents(docs)

    def query(self, question: str) -> str:
        engine = self._index.as_query_engine()
        return str(engine.query(question))

    def save(self) -> None:
        """Persist the collection if supported.

        Milvus handles persistence server side, so this method is only a
        compatibility shim.  If the underlying store exposes a ``flush``
        method we call it, otherwise a ``NotImplementedError`` is raised so
        callers know persistence isn't available in this environment.
        """
        flush = getattr(self._store, "flush", None)
        if callable(flush):  # pragma: no cover - depends on pymilvus version
            try:
                flush()
            except Exception as exc:  # pragma: no cover - optional backend
                raise NotImplementedError(
                    "Milvus persistence failed; ensure a running Milvus server"
                ) from exc
        else:
            raise NotImplementedError(
                "Milvus persistence not implemented in this environment"
            )

    def delete_by_doc_id(self, doc_id: int) -> None:
        """Delete a document by ID from the Milvus collection if supported."""
        try:
            self._store.delete(doc_id)
        except Exception:
            # If delete is unsupported or the backend is unavailable, ignore
            pass

    def delete_by_source_file(self, source_file: str) -> None:
        """Delete all documents originating from ``source_file``.

        This feature requires filtering the Milvus collection by metadata which
        isn't currently implemented.  Callers should switch to the FAISS backend
        if they need per-file deletion.
        """
        raise NotImplementedError(
            "delete_by_source_file is not implemented for the Milvus backend"
        )


def get_vector_store(
    workspace_path: str, **kwargs
) -> FAISSVectorStore | MilvusVectorStoreWrapper:
    """Return a vector store instance based on ``TEXTURA_VECTOR_BACKEND``."""
    backend = os.getenv("TEXTURA_VECTOR_BACKEND", "milvus").lower()
    if backend == "faiss":
        return FAISSVectorStore(workspace_path=workspace_path, **kwargs)
    return MilvusVectorStoreWrapper(**kwargs)


if __name__ == "__main__":
    # Example Usage
    test_workspace_vs = Path("_test_workspace_vs")
    test_workspace_vs.mkdir(exist_ok=True)

    # Clean up previous test files if they exist
    if (test_workspace_vs / "index" / "faiss.index").exists():
        (test_workspace_vs / "index" / "faiss.index").unlink()
    if (test_workspace_vs / "index" / "docs.jsonl").exists():
        (test_workspace_vs / "index" / "docs.jsonl").unlink()

    vector_store = FAISSVectorStore(workspace_path=str(test_workspace_vs))

    # Simulate some embeddings (e.g., from the Embedder)
    # In a real scenario, these would come from the Embedder class
    try:
        from sentence_transformers import SentenceTransformer  # For example

        model = SentenceTransformer(
            "BAAI/bge-small-en-v1.5"
        )  # ensure this is installed

        sample_texts = ["Hello world", "FAISS is cool", "Another document here"]
        sample_embeddings = model.encode(sample_texts)

        vector_store.add_embeddings(
            sample_texts, list(sample_embeddings), source_file="example.txt"
        )
        vector_store.save()

        # Test loading
        print("\n--- Reloading Vector Store ---")
        vector_store_loaded = FAISSVectorStore(workspace_path=str(test_workspace_vs))
        print(
            f"Loaded index size: {vector_store_loaded.index.ntotal if vector_store_loaded.index else 0}"
        )
        print(f"Loaded documents count: {len(vector_store_loaded.documents)}")

        if vector_store_loaded.index and vector_store_loaded.index.ntotal > 0:
            print("\n--- Searching ---")
            query_text = "A document about FAISS"
            query_embedding = model.encode([query_text])[0]

            search_results = vector_store_loaded.search(query_embedding, k=2)
            print(f"Search results for '{query_text}':")
            for res in search_results:
                print(
                    f"  ID: {res['id']}, Source: {res['source_file']}, Text: '{res['text']}', Distance: {res['distance']:.4f}"
                )
        else:
            print("Skipping search test as index is empty after loading.")

    except ImportError:
        print(
            "SentenceTransformer not installed. Skipping FAISSVectorStore example with live embeddings."
        )
    except Exception as e:
        print(f"An error occurred in FAISSVectorStore example: {e}")

    # Clean up
    # import shutil
    # shutil.rmtree(test_workspace_vs)
