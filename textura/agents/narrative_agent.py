from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Iterable

import yaml
from dateutil import parser as date_parser

from textura.extraction.models import EventV1


class NarrativeAgent:
    """Generates the high level Narrative.md for a workspace."""

    def __init__(
        self, workspace_path: str, llm_client: Callable[[str], str] | None = None
    ) -> None:
        self.workspace_path = Path(workspace_path)
        self.vault_path = self.workspace_path / "vault"
        self.llm_client = llm_client or (lambda prompt: "")

    def _load_prompt_template(self) -> str:
        prompt_path = (
            Path(__file__).resolve().parents[1] / "_meta" / "prompts" / "narrative.yaml"
        )
        with open(prompt_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return data.get("prompt", "{events}\n{timelines}")

    def _timeline_links_from_events(self, events: Iterable[EventV1]) -> list[str]:
        links: set[str] = set()
        for event in events:
            try:
                dt = date_parser.parse(event.timestamp)
            except Exception:
                continue
            year = dt.year
            month = dt.month
            links.add(f"[[timelines/{year}.md]]")
            links.add(f"[[timelines/{year}-{month:02d}.md]]")
        return sorted(links)

    def generate_narrative(self, events: list[EventV1]) -> Path:
        """Call the LLM to create Narrative.md from events."""
        prompt_template = self._load_prompt_template()
        events_text = "\n".join(f"- {e.timestamp}: {e.description}" for e in events)
        timelines = " ".join(self._timeline_links_from_events(events))
        prompt = prompt_template.format(events=events_text, timelines=timelines)
        narrative_text = self.llm_client(prompt)
        self.vault_path.mkdir(parents=True, exist_ok=True)
        narrative_path = self.vault_path / "Narrative.md"
        narrative_path.write_text(narrative_text, encoding="utf-8")
        return narrative_path
