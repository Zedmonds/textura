from __future__ import annotations

"""Optional Milvus-backed retrieval agent."""

# The heavy LlamaIndex imports are performed lazily inside the class so this
# module can be imported without the optional dependencies installed.

GoogleGenAI = None


class RetrievalAgent:
    """Simple retrieval agent backed by Milvus via LlamaIndex.

    The heavy ``llama_index`` and ``pymilvus`` dependencies are only imported
    when an instance is created so the module can be imported without them
    installed.
    """

    def __init__(
        self,
        collection_name: str = "textura",
        host: str = "localhost",
        port: str = "19530",
    ) -> None:
        try:
            from llama_index.core import ServiceContext, VectorStoreIndex
            from llama_index.vector_stores.milvus import MilvusVectorStore

            try:
                from llama_index.llms.google_genai import GoogleGenAI as _GoogleGenAI
            except Exception:  # pragma: no cover - optional dependency
                _GoogleGenAI = None
        except Exception as exc:
            raise ImportError(
                "RetrievalAgent requires `llama_index` with Milvus support"
            ) from exc

        self.vector_store = MilvusVectorStore(
            collection_name=collection_name,
            host=host,
            port=port,
        )
        self.index = VectorStoreIndex.from_vector_store(self.vector_store)
        if _GoogleGenAI is not None:
            self.llm = _GoogleGenAI(model="models/gemini-pro")
        else:  # pragma: no cover - fallback if LlamaIndex lacks this class
            self.llm = None
        self.query_engine = self.index.as_chat_engine(
            service_context=ServiceContext.from_defaults(llm=self.llm)
        )

    def insert_documents(self, texts: list[str]) -> None:
        try:
            from llama_index.core import Document
        except Exception as exc:
            raise ImportError(
                "insert_documents requires `llama_index` to be installed"
            ) from exc

        docs = [Document(text=t) for t in texts]
        self.index.insert_documents(docs)

    def query(self, question: str) -> str:
        response = self.query_engine.chat(question)
        return str(response)
