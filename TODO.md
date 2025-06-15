# Textura - Project TODO & Roadmap

This document tracks the development progress for Textura, from the initial Proof-of-Concept to the v1.0 release. It's a living document that will be updated as tasks are completed and priorities evolve.

## Current Focus: Proof-of-Concept (PoC)

### Definition of Done

A successful PoC will demonstrate the core pipeline by processing a folder of documents to produce:
- [ ] `Narrative.md` (≥ 500 words of synthesized text)
- [ ] `_Timelines/YYYY/MM.md` (at least one timeline note with event links)
- [ ] `_Mysteries/` (at least three mystery notes with backlinks)
- [ ] `_Meta/log.jsonl` (≥ 10 structured log entries)
- [ ] Successfully opens in Obsidian without broken links
- [ ] CLI workflow completes without errors: `init` → `ingest` → `extract` → `weave`
- [ ] CI pipeline passes on `main` branch

## Active Development

### Backlog (Prioritized)

#### Core Infrastructure
- [ ] **CLI Implementation**
  - [ ] Set up `click` commands for `init`, `ingest`, `extract`, `weave`
  - [ ] Implement `--workspace` and `--source` arguments
  - [ ] Add `--stats` flag for run analytics

- [ ] **Ingestion Pipeline**
  - [ ] Source file watcher with SHA256 hashing (BR-001)
  - [ ] Document chunking strategy
  - [ ] Vector store integration (Milvus/FAISS)
  - [ ] Stale data cleanup (BR-003)

#### Core Features
- [ ] **Extractor Agent**
  - [ ] Pydantic models for Events, Mysteries
  - [ ] Schema-first extraction prompt
  - [ ] LLM integration (Gemini)
  - [ ] Metadata logging to Metacog

- [ ] **Vault Writer**
  - [ ] Markdown template system
  - [ ] Human-edit preservation (BR-002)
  - [ ] Metadata comment injection

- [ ] **Timeline Builder**
  - [ ] Year/Month note generation (BR-008)
  - [ ] Event grouping by date
  - [ ] Wikilink generation

- [ ] **Mystery Investigation**
  - [ ] Vector similarity search (k=5)
  - [ ] Lead generation from context
  - [ ] Status tracking

### In Progress

*No active tasks currently in progress.*

### Recently Completed

- [x] **Project Setup**
  - [x] Python 3.12+ environment
  - [x] `pyproject.toml` with dependencies
  - [x] Development tooling (ruff, mypy, black, isort)
  - [x] Basic project structure

## Future Sprints

### Post-PoC Features
- [ ] **Enhanced Narrative Generation**
  - [ ] Multi-document summarization
  - [ ] Temporal narrative flow
  - [ ] Key event highlighting

- [ ] **Advanced Mystery Resolution**
  - [ ] Multi-hop reasoning
  - [ ] Evidence collection
  - [ ] Hypothesis tracking

- [ ] **Local Model Support**
  - [ ] Ollama integration
  - [ ] Quantized model support
  - [ ] GPU acceleration
    -   Implement a more sophisticated caching layer for LLM calls (e.g., using Redis or a local SQLite DB).
    -   Parallelize the chunking and embedding processes.
*   **[FEATURE] Pluggable Architecture:**
    -   Refactor core components (`Reader`, `Embedder`, `VectorStore`) to use formal plugin base classes.
*   **[FEATURE] GUI / Obsidian Plugin:**
    -   A simple status panel inside Obsidian to show Textura's last run, stats, and a "Re-weave" button.
*   **[FEATURE] Web Content Ingestion:**
    -   Add a `textura ingest --url <URL>` command to process web pages.

---

Feel free to pick up a task from the `To Do` list, create a new GitHub Issue referencing it, and start a discussion
