"""Agent for investigating Mystery notes."""

from __future__ import annotations

from typing import Any


class MysteryAgent:
    """Simple agent that queries a vector store for clues."""

    DEFAULT_TOP_K = 5

    def investigate(
        self, mystery: Any, vector_store: Any, k: int | None = None
    ) -> dict[str, Any]:
        """Search the vector store for context related to the mystery."""

        top_k = k if k is not None else self.DEFAULT_TOP_K
        question = getattr(mystery, "question", str(mystery))

        results = vector_store.search(question, k=top_k)

        return {"question": question, "results": results}
