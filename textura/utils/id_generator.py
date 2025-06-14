"""Utility class for generating unique identifiers."""

from uuid import uuid4


class IDGenerator:
    """Simple unique ID generator."""

    def generate_id(self) -> str:
        """Return a new unique identifier."""
        return str(uuid4())
