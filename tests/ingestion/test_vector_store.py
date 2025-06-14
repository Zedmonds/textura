import os
from pathlib import Path

import pytest

import numpy as np

from textura.ingestion.vector_store import (
    FAISSVectorStore,
    MilvusVectorStoreWrapper,
    get_vector_store,
)


def test_get_vector_store_selects_backend(tmp_path: Path):
    os.environ["TEXTURA_VECTOR_BACKEND"] = "faiss"
    vs = get_vector_store(workspace_path=str(tmp_path))
    assert isinstance(vs, FAISSVectorStore)

    os.environ["TEXTURA_VECTOR_BACKEND"] = "milvus"
    vs = get_vector_store(workspace_path=str(tmp_path))
    assert isinstance(vs, MilvusVectorStoreWrapper)


def test_faiss_delete_by_doc_id(tmp_path: Path):
    store = FAISSVectorStore(workspace_path=str(tmp_path))
    emb1 = np.array([0.1, 0.2], dtype=np.float32)
    emb2 = np.array([0.3, 0.4], dtype=np.float32)
    store.add_embeddings(["a", "b"], [emb1, emb2], source_file="file.txt")

    assert store.index.ntotal == 2
    delete_id = store.documents[0]["id"]
    store.delete_by_doc_id(delete_id)

    assert store.index.ntotal == 1
    assert all(doc["id"] != delete_id for doc in store.documents)


def test_milvus_methods_raise_or_importerror(tmp_path: Path):
    os.environ["TEXTURA_VECTOR_BACKEND"] = "milvus"
    try:
        vs = get_vector_store(workspace_path=str(tmp_path))
    except ImportError:
        pytest.skip("Milvus dependencies are not installed")

    assert isinstance(vs, MilvusVectorStoreWrapper)
    with pytest.raises(NotImplementedError):
        vs.save()
    with pytest.raises(NotImplementedError):
        vs.delete_by_source_file("file.txt")
