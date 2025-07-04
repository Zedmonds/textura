# Textura

![Python Version](https://img.shields.io/badge/python-3.12%2B-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Works with Obsidian](https://img.shields.io/badge/Obsidian-Ready-purple.svg?logo=obsidian)

**Textura** is your open-source, AI-powered weaver for turning messy document collections into a structured, narrative-driven Obsidian knowledge garden.

---

## 🌟 Vision

> Every researcher can cultivate a living knowledge garden that learns and reflects alongside them.

---

## 💡 The Problem Textura Solves

Today's researchers face a paradox: abundant information, but a severe bottleneck in turning it into usable knowledge. Traditional PKM tools demand immense manual effort, while AI solutions are often opaque "black boxes." Textura bridges this gap.

---

## ✨ How Textura Transforms Your Documents

_(This is where we highlight the core differentiators: Narrative, Mystery, Metacognition. Explain them simply but powerfully.)_

Textura uniquely combines the power of AI with the transparency of a personal knowledge management system. It's not just a note-taker; it's a **metacognitive agent** that:

- **Weaves a Narrative:** Automatically structures your corpus into a chronological story, organized by year and month notes, with an overarching `Narrative.md` entry point.
- **Hunts for Mysteries:** Identifies unanswered questions and ambiguities within your documents, flagging them as `Mystery` notes. On subsequent runs, Textura actively searches for clues, helping you pinpoint knowledge gaps.
- **Explains Itself (Metacognition):** Generates a `_Meta/` folder, documenting its own architecture, prompt history, and decision-making process. This provides unprecedented transparency, allowing you to audit and trust the AI's work.
- **Obsidian-Native Output:** Produces clean, interlinked Markdown notes, ready to be opened directly in Obsidian with zero special plugins.

---

## 🚀 Key Features

- **Narrative Generation:** Chronological stories directly from your documents.
- **Mystery Detection & Investigation:** Turns unknowns into active research prompts.
- **Self-Documenting Agent (`_Meta/`):** Understand Textura's reasoning and evolution.
- **Atomic Note Creation:** Extracts key facts and ideas into individual, linked Markdown notes.
- **Temporal Organization:** Auto-generates Year and Month notes, acting as living timelines.
- **Automated Linking:** Intelligent bidirectional linking (`[[wikilinks]]`) between notes.
- **Human-Override Friendly:** Preserves your manual edits in auto-generated notes.
- **Incremental Processing:** Efficiently processes only new or changed files on subsequent runs.
- **Local-First & Private:** Your data stays on your machine unless you explicitly configure remote LLM APIs.

---

## Core Commands

### `textura ingest`

Ingests data from a source into the Textura workspace.

**Options:**

- `--workspace <path>`: Path to the Textura workspace (default: `textura_workspace`).
- `--source <path>`: Path to the source data directory or a single file to ingest (required).
- `--task-prime <scheme>`: (Optional) Primes text chunks for a specific classification task before embedding. Use the desired scheme name (e.g., 'dewey', 'lcc'). This helps create task-aware embeddings.

**Example:**

```bash
textura --workspace my_proj ingest --source ./my_documents --task-prime dewey
```

### `textura classify`

Classifies documents within the workspace using a specified scheme and anchor vectors. This command updates document metadata with classification results (`shelf_id`, `shelf_score`) and can also update linked Markdown notes in the vault.

**Options:**

- `--workspace <path>`: Path to the Textura workspace (default: `textura_workspace`, required).
- `--scheme <scheme>`: The classification scheme to use (e.g., 'dewey', 'lcc', required). This scheme should correspond to the task priming used during ingest if applicable, and the provided anchors file.
- `--anchors-file <path>`: Path to a JSON file containing the anchor vectors for the specified scheme (required). The JSON file should be a dictionary where keys are anchor labels (shelf_ids) and values are the vector embeddings.

**Example:**

```bash
textura --workspace my_proj classify --scheme dewey --anchors-file ./config/dewey_anchors.json
```

---

## 🛠️ Getting Started (Proof of Concept)

This section outlines how to get the very first version of Textura up and running.

### Prerequisites

- Python 3.12+
- A Google Cloud Project with the Gemini API enabled (for LLM access). You will need `GOOGLE_APPLICATION_CREDENTIALS` or a direct API key.
- Obsidian (optional, but recommended to view the output).

## 🚀 Installation

### Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) (recommended) or pip
- Git

### Quick Start with uv

1. **Install uv** (if you haven't already):

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Clone and set up the project**:

   ```bash
   # Clone the repository
   git clone https://github.com/franklinbaldo/textura.git
   cd textura

   # Create and activate a virtual environment
   uv venv
   source .venv/bin/activate  # On Windows: `.venv\Scripts\activate`

   # Install the package in development mode with all dependencies
   uv sync
   uv pip install -e .
   ```

### Alternative: Using pip

```bash
# Clone the repository
git clone https://github.com/franklinbaldo/textura.git
cd textura

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: `.venv\Scripts\activate`

# Install the package in development mode
pip install -e .
```

## 🛠️ Development

### Versioning

Textura uses [Semantic Versioning](https://semver.org/) (SemVer) for version numbers.

- **Patch version** (0.0.x): Incremented for bug fixes and minor changes
- **Minor version** (0.x.0): Incremented for new features that are backward compatible
- **Major version** (x.0.0): Incremented for breaking changes

To manually bump the version (e.g., for a minor or major version):

```bash
# For a patch version bump
bump2version patch

# For a minor version bump
bump2version minor

# For a major version bump
bump2version major
```

### Setting Up Development Environment

1. **Install development dependencies**:

   ```bash
   uv pip install -e ".[dev]"
   ```

2. **Run tests**:

   ```bash
   uv run pytest
   ```

3. **Run linters and formatters**:
   ```bash
   uv run ruff check .
   uv run ruff format .
   ```

### Development Workflow with uv

Textura uses `uv` for dependency management and development workflows. Here are some common tasks:

### Managing Dependencies

```bash
# Add a new dependency
uv add package_name

# Add a dependency with version specifiers
uv add "package>=2.0.0,<3.0.0"

# Remove a dependency
uv remove package_name

# Update all dependencies
uv sync --upgrade

# View dependency tree
uv tree
```

### Running the Application

```bash
# Run the textura CLI
textura --help

# Or run directly with uv run
uv run textura --help

# Run a Python script directly
uv run script.py

# Run a tool like Ruff
uv run tool ruff check .  # or use the shorter: uvx ruff check .
```

### Python Version Management

```bash
# List available Python versions
uv python list

# Install a specific Python version
uv python install 3.12

# Pin the project to a specific Python version
uv python pin 3.12
```

### Updating uv

```bash
# Update uv to the latest version
uv self update
```

## 🚀 Basic Usage

1.  **Initialize your Textura Workspace:**
    This creates the `textura_workspace/` directory which will store all internal data and your Obsidian vault.

    ```bash
    textura init --workspace ./my_textura_project
    ```

2.  **Ingest your Documents:**
    Point Textura to your source folder. It will read, chunk, embed, and index your documents.

    ```bash
    textura ingest --workspace ./my_textura_project --source /path/to/your/documents
    # Example with task priming:
    # textura ingest --workspace ./my_textura_project --source /path/to/your/documents --task-prime dewey_like_scheme
    ```

3.  **Extract Structured Data:**
    Run the extraction pass to create `extractions.jsonl` from the ingested chunks. This step uses your configured LLM to identify events and mysteries.

    ```bash
    textura extract --workspace ./my_textura_project
    ```

4.  **Weave Your Knowledge Garden:**
    This is the core step. Textura reads `extractions.jsonl`, writes notes to the vault, and builds timelines. The output will be in `./my_textura_project/vault/`.

    ```bash
    textura weave --workspace ./my_textura_project
    ```

5.  **Explore in Obsidian:**
    Open the `./my_textura_project/vault/` folder as a new vault in Obsidian!

6.  **(Optional) Classify Documents:**
    If you have defined anchor vectors for a classification scheme, you can classify the ingested documents.

    ```bash
    textura classify --workspace ./my_textura_project --scheme your_scheme_name --anchors-file /path/to/your_anchors.json
    ```

## How to Weave

The weave pipeline is split into three explicit CLI commands. After ingesting
your source files you must run `textura extract` to produce structured
`extractions.jsonl`. The `textura weave` command then reads those extractions,
writes Markdown notes to the vault, and builds the timeline view. A minimal
session looks like:

```bash
export TEXTURA_VECTOR_BACKEND=faiss  # optional, defaults to milvus
textura init --workspace ./my_textura_project
textura ingest --workspace ./my_textura_project --source ./docs
textura extract --workspace ./my_textura_project
textura weave --workspace ./my_textura_project --stats
```

**Development Note:** Textura now uses LlamaIndex for document parsing. Milvus
is the default vector store, but using it is optional. Set
`TEXTURA_VECTOR_BACKEND=faiss` to rely on a lightweight local store. Gemini
remains the primary LLM interface.

---

## ⚙️ Configuration

Textura uses environment variables for configuration. Copy `.env.example` to
`.env` and fill in your API keys and desired settings to get started quickly.

| Environment Variable        | Default                      | Description                                                                                                                                                                                                                              |
| :-------------------------- | :--------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TEXTURA_LLM_MODEL`         | `gemini-1.5-pro`             | The LLM model to use.                                                                                                                                                                                                                    |
| `TEXTURA_EMBEDDER_PROVIDER` | `gemini`                     | The embedding provider to use. Options: `local` (SentenceTransformer), `openai`, `gemini`.                                                                                                                                               |
| `TEXTURA_EMBED_MODEL`       | `gemini-embedding-exp-03-07` | The embedding model to use. If `TEXTURA_EMBEDDER_PROVIDER=local`, this can be any SentenceTransformer model name. For `openai` or `gemini` providers, specify the respective API model name (e.g., `text-embedding-3-small` for OpenAI). |
| `OPENAI_API_KEY`            |                              | Your OpenAI API key. Required if `TEXTURA_EMBEDDER_PROVIDER` is `openai`.                                                                                                                                                                |
| `GEMINI_API_KEY`            |                              | Your Gemini API key. Required if `TEXTURA_EMBEDDER_PROVIDER` is `gemini`.                                                                                                                                                                |
| `TEXTURA_VECTOR_BACKEND`    | `milvus`                     | The vector store backend (`milvus` or `faiss`).                                                                                                                                                                                          |
| `TEXTURA_CHUNK_SIZE`        | `1024`                       | Max token count for text chunks.                                                                                                                                                                                                         |
| `TEXTURA_CHUNK_OVERLAP`     | `128`                        | Overlap in tokens between chunks.                                                                                                                                                                                                        |

Gemini is free for generating embeddings. A basic example using the Google SDK:

```python
from google import genai

client = genai.Client(api_key="GEMINI_API_KEY")

result = client.models.embed_content(
    model="gemini-embedding-exp-03-07",
    contents="What is the meaning of life?",
)

print(result.embeddings)
```

Milvus itself is optional. If you don't have a running Milvus server, set
`TEXTURA_VECTOR_BACKEND=faiss` to use a purely local FAISS store instead.

The `RetrievalAgent` in `textura.agents` also relies on LlamaIndex's Milvus
vector store. These libraries are optional; importing the module works without
them, but instantiating `RetrievalAgent` will raise an `ImportError` if they are
missing.

---

## 🛣️ Roadmap & Contributing

Textura is in its early stages. We have an ambitious roadmap towards a v1.0 release.

- **Phase 1 (PoC):** Core ingestion, basic extraction, and narrative generation.
- **Phase 2 (MVP):** Full Mystery workflow, improved metacognition, and human-override detection.
- **Phase 3 (Alpha):** Enhanced PDF handling, more robust error recovery, and community feedback integration.

We welcome contributions! Please see our [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines, and check our [Issues](https://github.com/franklinbaldo/textura/issues) for open tasks.

---

## 🛡️ Security & Privacy

Textura is designed with privacy in mind. Embeddings are generated using Google's Gemini API by default, which means text is sent to Google. You may switch to a local model or other providers if you prefer. API keys are handled securely via environment variables and are never stored persistently.

---

## 📜 License

Textura is released under the [MIT License](LICENSE).

---

## 🙏 Acknowledgements

- Leverages [Obsidian](https://obsidian.md/) for knowledge visualization
- Inspired by the incredible work in LLMs and PKM communities
