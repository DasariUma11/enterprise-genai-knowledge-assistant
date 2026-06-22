# Enterprise GenAI Knowledge Assistant

## Application Objective

The goal of this application is to develop a Generative AI–powered enterprise document Q&A system that enables users to query uploaded documents using autonomous AI agents. The system uses Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), and Agentic AI frameworks (LangGraph) to retrieve relevant information, reason over it, and generate accurate, context-aware responses with source citations.

Supported upload formats: **PDF, TXT, CSV, and Excel (XLSX/XLS)**.

---

## Completed Tasks Checklist

- [x] **Task 1:** Initialized modular project architecture and self-validating Pydantic core settings (`app/core/app_settings.py`).
- [x] **Task 2:** Built an enterprise wide-viewport web application using Streamlit with a FastAPI backend and UI/API mode toggle.
- [x] **Task 3:** Built an error-trapped format parser engine handling PDF, TXT, CSV, and Excel (XLSX/XLS) formats.
- [x] **Task 4:** Implemented overlapping chunk splitters (1000 block size / 200 overlap character windows).
- [x] **Task 5:** Structured persistent on-disk database indexing using ChromaDB and Google's `gemini-embedding-001` model.
- [x] **Task 6:** Developed high-recall vector cosine similarity search APIs (Top-K = 5).
- [x] **Task 7:** Connected context prompts safely to Google's `gemini-2.5-flash` core LLM.
- [x] **Task 8:** Structured sequential agent graphs using LangGraph (Planner, Retriever, Reasoner, Validator).
- [x] **Task 9:** Added input validation, output guardrails, error handling, logging, and health monitoring.
- [x] **Task 10:** Containerized the workspace using Docker and docker-compose, compiled GKE deploy script, MCP agent, and full documentation.

---

## Key Technical Enhancements

- **Dual-layer architecture:** `python main.py` starts FastAPI (:8000) and Streamlit (:8501) together; UI/API mode toggle in the Streamlit header.
- **LangGraph agent pipeline:** Sequential Planner → Retriever → Reasoner → Validator with state tracking and iteration counter.
- **Grounding guardrails:** Reasoner prompt restricts answers to retrieved context only; Validator checks empty output, unsafe patterns, and missing context.
- **Duplicate prevention:** MD5 `version_hash` + `check_existing_document()` before re-indexing.
- **Input validation:** File type whitelist, 10 MB max file size, query length limits via `input_validators.py`.
- **Persistent vector store:** On-disk ChromaDB under `data/chroma_db/` with volume mounts in Docker and GKE PersistentVolume.
- **Health monitoring:** `/healthcheck` reports API key status and chunk count.
- **GKE deployment pipeline:** One-command `./deploy/deploy_to_gke.sh` with `linux/amd64` cross-build for Apple Silicon Macs.
- **Optional MCP deployment agent:** Cursor automation via `deploy/mcp_server/`.

---

## Project Tree Structure

```
enterprise-genai-knowledge-assistant/
├── app/
│   ├── api/                         # FastAPI routes and Pydantic models
│   │   ├── fastapi_app.py
│   │   └── api_routes.py
│   ├── agents/                      # LangGraph graph and agent nodes
│   │   ├── rag_agent_graph.py
│   │   └── rag_agent_nodes.py
│   ├── core/
│   │   └── app_settings.py          # Pydantic environment configuration
│   ├── services/
│   │   ├── document_ingestion.py    # PDF, TXT, CSV, Excel document parser
│   │   └── chroma_vector_store.py   # ChromaDB interface and embeddings
│   ├── ui/
│   │   └── knowledge_assistant_ui.py  # Streamlit landing page
│   ├── app_launcher.py              # Starts API + UI together
│   └── utils/                       # Logging, input validation
├── deploy/
│   ├── deploy_to_gke.sh             # One-command GKE deploy
│   ├── k8s/                         # Kubernetes manifests
│   └── mcp_server/                  # MCP deployment agent (optional)
├── scripts/
│   ├── test_local.py                # Local API end-to-end test
│   ├── test_docker_local.sh         # Docker smoke test
│   ├── index_samples.py             # Pre-index demo documents
│   └── create_submission_zip.sh     # Submission packaging
├── data/
│   └── sample/                      # Demo documents
├── .dockerignore
├── .env.example
├── docker-compose.yml
├── Dockerfile
├── DOCUMENTATION.md                 # Full architecture and deployment guide
├── main.py                          # Application entry point
├── README.md
└── requirements.txt
```

---

## Local Setup & Execution

### 1. Installation

Ensure you have **Python 3.12+** installed. Activate your virtual environment and install dependencies:

```bash
cd enterprise-genai-knowledge-assistant
python -m venv venv
source venv/bin/activate          # macOS/Linux
# venv\Scripts\activate           # Windows
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env                # set GOOGLE_API_KEY=your_key_here
```

### 2. Run Sanity Environment Test

Before launching the UI, confirm your environment and Pydantic settings load correctly:

```bash
python -c "from app.core.app_settings import settings; print('API key loaded:', settings.google_api_key[:8] + '...' if settings.api_key_configured else 'NOT SET')"
```

For a full end-to-end test (requires the API to be running — see step 3):

```bash
python scripts/test_local.py
```

### 3. Launch App Panel

```bash
python main.py                      # starts API (:8000) + Streamlit UI (:8501)
```

| Service | URL |
|---------|-----|
| Streamlit UI | http://localhost:8501 |
| FastAPI Swagger | http://localhost:8000/docs |
| Health check | http://localhost:8000/healthcheck |

**Optional:** pre-index sample documents with `python scripts/index_samples.py`.

**Advanced launch modes:**

```bash
python main.py api                  # FastAPI only
python main.py ui                   # Streamlit only (API must be running)
python main.py api --reload         # API with auto-reload (development)
```

---

## Docker Container Deployment

### 1. Verification & Initialization Guardrails

Before running any containerization steps:

- Install [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/) (Apple chip or Intel build for your Mac).
- Confirm Docker Desktop shows **Engine Running** (green status bar in the Docker UI).
- Verify the CLI tools:
  ```bash
  docker --version && docker compose version && docker info
  ```
- Set `GOOGLE_API_KEY` in `.env`; ensure ~4 GB RAM and ~2 GB disk are free.

### 2. Build and Launch

```bash
cp .env.example .env                # set GOOGLE_API_KEY=your_key_here
docker compose up --build
```

| Service | URL |
|---------|-----|
| Streamlit UI | http://localhost:8501 |
| FastAPI API | http://localhost:8000/docs |

Data persists in `./data/` and logs in `./logs/` via volume mounts.

### 3. Verify Deployment

```bash
./scripts/test_docker_local.sh      # smoke test: healthcheck, upload, query
```

Full Docker setup details: [DOCUMENTATION.md §7](DOCUMENTATION.md#7-deployment).

### 4. Session Tear-Down & Resource Cleanup

Once your evaluation session is complete, stop the server and remove the container to free ports 8000 and 8501:

```bash
# Ctrl+C in the terminal running docker compose, then:
docker compose down
```

---

## Deploy to GKE (External)

```bash
cp deploy/.env.example deploy/.env   # Docker Hub username, GCP project, cluster, API key
./deploy/deploy_to_gke.sh
```

Opens at `http://<EXTERNAL_IP>/` when complete.

**Apple Silicon Macs:** GKE nodes require `linux/amd64` images. The deploy script builds with `--platform linux/amd64` automatically; plain `docker build` on Mac produces arm64 images that fail on GKE. See [DOCUMENTATION.md §7 — External troubleshooting](DOCUMENTATION.md#external-troubleshooting).

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/healthcheck` | Health status |
| POST | `/uploadDocuments` | Upload and index documents |
| POST | `/query` | Ask a natural language question |

---

## Project Submission Packaging

To bundle the finished project while skipping local development caches and secrets, run:

```bash
bash scripts/create_submission_zip.sh
```

Creates `enterprise-genai-knowledge-assistant-submission.zip` in the parent directory, excluding `venv/`, `.env`, `data/chroma_db/`, `logs/`, and deploy secrets.

---

## Documentation

See [DOCUMENTATION.md](DOCUMENTATION.md) for:

- Architecture diagrams and agent workflow
- Local + GKE deployment (step-by-step)
- MCP deployment agent tools
- Reliability controls, limitations, and security
