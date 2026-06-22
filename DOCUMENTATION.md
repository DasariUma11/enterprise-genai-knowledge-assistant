# Enterprise GenAI Knowledge Assistant — Capstone Project Documentation

**Author:** GenAI ML Learner  
**Submission Date:** June 2026  
**Project:** Enterprise GenAI Knowledge Assistant with Agentic RAG

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture Diagram](#2-architecture-diagram)
3. [Capstone Task Mapping](#3-capstone-task-mapping)
4. [Agent Workflow](#4-agent-workflow)
  - [Agent Workflow Diagram](#agent-workflow-diagram)
5. [System Setup](#5-system-setup)
6. [API & UI Usage](#6-api--ui-usage)
7. [Deployment](#7-deployment)
  - [GKE Deployment Diagram](#gke-deployment-diagram)
8. [Reliability & Safety Controls](#8-reliability--safety-controls)
9. [Limitations](#9-limitations)
10. [Challenges Faced](#10-challenges-faced)
11. [Assumptions & Security](#11-assumptions--security)
12. [Enterprise Productionization Roadmap](#12-enterprise-productionization-roadmap)

---

## 1. System Overview

This application enables users to **upload enterprise documents** (PDF, TXT, CSV, Excel) and **ask natural language questions**. The system:

1. Parses and cleans documents
2. Chunks text for semantic search
3. Generates embeddings and stores them in **ChromaDB**
4. Uses a **LangGraph agent pipeline** to plan, retrieve, reason, and validate answers
5. Generates grounded responses using **Google Gemini 2.5 Flash**

### Technology Stack


| Layer           | Technology                          |
| --------------- | ----------------------------------- |
| Language        | Python 3.12                         |
| Web API         | FastAPI                             |
| Web UI          | Streamlit                           |
| Vector DB       | ChromaDB                            |
| Embeddings      | Google text-embedding-004 (768-dim) |
| LLM             | Google Gemini 2.5 Flash             |
| Agent Framework | LangGraph                           |
| Container       | Docker (python:3.12-slim-bookworm)  |
| Cloud           | GCP GKE, Docker Hub                 |


---

## 2. Architecture Diagram

Technical Architecture

*Figure 1 — System architecture (image file: `docs/Technical_Architecture.png`). To add or replace diagrams, save a `.png` / `.jpg` under `docs/` and reference it with `![alt text](docs/your-image.png)` — do not paste binary image data into this file.*

The ASCII diagram below matches the same layout for plain-text readers:

```
┌─────────────────────────────────────────────────────────────────────┐
│              PRESENTATION LAYER — Single Landing Page                │
│                                                                      │
│  Default launch: python main.py → Streamlit UI (port 8501)          │
│  FastAPI backend auto-started (port 8000)                           │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  HEADER: App Title                    [UI Mode | API Mode]   │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  STREAMLIT UI MODE (default):                                       │
│  ┌─────────────────────┐  ┌──────────────────────────────────────┐  │
│  │  LEFT PANEL (30%)   │  │  CENTER PANEL (70%)                  │  │
│  │  Upload Documents   │  │  Ask a Question                      │  │
│  │  - File uploader    │  │  - Search bar                        │  │
│  │  - Upload & Index   │  │  - [Run Agent] button                │  │
│  │  - System status    │  │  - Agent response + details          │  │
│  └─────────┬───────────┘  └──────────────────┬───────────────────┘  │
│            │                                    │                     │
│  API MODE (toggle top-right):                   │                     │
│  ┌──────────────────────────────────────────────┴───────────────────┐  │
│  │  Embedded FastAPI Swagger (/docs) + endpoint summary            │  │
│  │  GET /healthcheck | POST /uploadDocuments | POST /query         │  │
│  └─────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│              RELIABILITY & SAFETY LAYER                              │
│  Input Validator (file type, size) │ Error Handler & Logger        │
│  Output Guardrails                 │ Health Check Monitoring        │
└─────────────────────────────┬───────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│              INGESTION & STORAGE LAYER (Yellow)                    │
│  ┌─────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ document_ingestion.py │→ │ chroma_vector_store.py │→ │ Embedding API │  │
│  │ Parse/Validate/ │  │ Recursive Split  │  │ text-embedding   │  │
│  │ Clean (MD5 hash)│  │ 1000 chars +     │  │ -004 (768-dim)   │  │
│  │ PDF/TXT/CSV/    │  │ 200 overlap      │  └────────┬─────────┘  │
│  │ XLSX/XLS        │  │ check_existing() │           │            │
│  └─────────────────┘  └──────────────────┘           ▼            │
│                                              ┌──────────────────┐  │
│                                              │ ChromaDB (disk)  │  │
│                                              │ version_hash meta│  │
│                                              └────────┬─────────┘  │
└───────────────────────────────────────────────────────┼─────────────┘
                                                        │
                              Query                     │ Top-K cosine
                              ▼                         │ similarity
┌─────────────────────────────────────────────────────────────────────┐
│              ORCHESTRATION LAYER (Blue) — LangGraph rag_agent_graph.py │
│                                                                      │
│  ┌──────────┐   ┌────────────┐   ┌──────────────┐   ┌───────────┐ │
│  │ PLANNER  │ → │ RETRIEVER  │ → │ REASONER     │ → │ VALIDATOR │ │
│  │ Node     │   │ Node       │   │ Node         │   │ Node      │ │
│  │ Decide   │   │ Top-5      │   │ Analyze      │   │ Grounding │ │
│  │ steps    │   │ chunks     │   │ context      │   │ & safety  │ │
│  └──────────┘   └────────────┘   └──────┬───────┘   └─────┬─────┘ │
│                                         │                  │       │
│                                         ▼                  ▼       │
│                              ┌──────────────────────────────────┐  │
│                              │ REASONING LAYER (Grey)           │  │
│                              │ Google Gemini 2.5 Flash          │  │
│                              │ Grounded response generation     │  │
│                              └──────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│              DEPLOYMENT (Green) —  GCP Pipeline              │
│  Docker Build → Docker Hub → GKE Deployment → Load Balancer       │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Capstone Task Mapping


| Task | Requirement            | Implementation                                                                            |
| ---- | ---------------------- | ----------------------------------------------------------------------------------------- |
| 1    | Project foundation     | Folder structure, venv, requirements.txt, .gitignore, main.py, `app/core/app_settings.py` |
| 2    | User interaction layer | Single Streamlit landing page + FastAPI backend with UI/API mode toggle                   |
| 3    | Document ingestion     | `app/services/document_ingestion.py` — PDF, TXT, CSV, Excel (XLSX/XLS)                    |
| 4    | Semantic search prep   | RecursiveCharacterTextSplitter — 1000 chars, 200 overlap                                  |
| 5    | Vector knowledge store | ChromaDB + Google text-embedding-004 + metadata                                           |
| 6    | Intelligent retrieval  | Top-K cosine similarity search in retriever node                                          |
| 7    | RAG pipeline           | Context + Gemini prompt with grounding instructions                                       |
| 8    | Agent-based reasoning  | LangGraph: Planner → Retriever → Reasoner → Validator                                     |
| 9    | Reliability & safety   | Input validation, error handling, logging, output validator                               |
| 10   | Deploy & document      | Docker, docker-compose, GKE deploy script, MCP agent, this documentation                  |


---

## 4. Agent Workflow

### Agent Roles


| Agent / Node          | Role                                  | Input                   | Output                          |
| --------------------- | ------------------------------------- | ----------------------- | ------------------------------- |
| **Planner**           | Decides steps to answer the query     | User question           | Step-by-step plan               |
| **Retriever**         | Fetches relevant chunks from ChromaDB | Query + plan            | Top-5 document chunks + sources |
| **Reasoner**          | Analyzes context, generates answer    | Query + plan + chunks   | Reasoning + grounded answer     |
| **Validator**         | Checks output quality and safety      | Answer + retrieved docs | Validation status + notes       |
| **State Incrementer** | Tracks iteration count                | Current state           | Updated iteration               |


### Flow

```
User Question
    │
    ▼
[Planner Node] ── "What steps are needed?"
    │
    ▼
[Retriever Node] ── Embed query → ChromaDB Top-5 similarity search
    │
    ▼
[Reasoner Node] ── Gemini generates answer ONLY from retrieved context
    │
    ▼
[Validator Node] ── Check grounding, empty output, unsafe patterns
    │
    ▼
Final Response (answer + sources + validation notes)
```

### Agent Workflow Diagram

The LangGraph pipeline runs **sequentially**: Planner → Retriever → Reasoner → Validator → State Incrementer → END (see `app/agents/rag_agent_graph.py`).

```mermaid
flowchart LR
    U[User Question] --> P[Planner]
    P -->|Step-by-step plan| R[Retriever]
    R -->|Top-5 chunks + sources| RE[Reasoner]
    RE -->|Reasoning + answer| V[Validator]
    V -->|Validation status| SI[State Incrementer]
    SI --> FR[Final Response]

    R -.->|similarity search| C[(ChromaDB)]
    P -.->|Gemini 2.5 Flash| G[[Google Gemini API]]
    RE -.->|Gemini 2.5 Flash| G
```

**ASCII version:**

```
                    ┌─────────────────────────────────────────────────────────┐
                    │              LangGraph Agent Pipeline                    │
                    └─────────────────────────────────────────────────────────┘

  User Question
       │
       ▼
  ┌──────────┐    plan (2–4 steps)     ┌────────────┐    Top-5 chunks
  │ PLANNER  │ ──────────────────────► │ RETRIEVER  │ ──────────────────┐
  │          │                           │            │                   │
  │ Gemini   │                           │ Embed +    │                   ▼
  │ LLM      │                           │ ChromaDB   │            ┌──────────┐
  └──────────┘                           │ search     │            │ ChromaDB │
       │                                 └────────────┘            └──────────┘
       │                                       │
       │                                       ▼
       │                                 ┌──────────┐    reasoning + answer
       │                                 │ REASONER │ ──────────────────┐
       │                                 │          │                   │
       │                                 │ Gemini   │                   ▼
       │                                 │ LLM      │            ┌───────────┐
       │                                 └──────────┘            │ VALIDATOR │
       │                                       │                 │ grounding │
       │                                       └────────────────►│ + safety  │
       │                                                         └─────┬─────┘
       │                                                               │
       │                                                               ▼
       │                                                    Final Response
       │                                              (answer + sources + notes)
       └──────────────────────────────────────────────────────────────────────►
```


| Node          | Implementation       | Key behavior                                          |
| ------------- | -------------------- | ----------------------------------------------------- |
| **Planner**   | `run_planner_step`   | Gemini outlines 2–4 steps to answer the query         |
| **Retriever** | `run_retriever_step` | Embeds query → ChromaDB top-5 similarity search       |
| **Reasoner**  | `run_reasoner_step`  | Gemini answers **only** from retrieved context        |
| **Validator** | `run_validator_step` | Checks empty output, unsafe patterns, missing context |


---

## Project Structure

```
enterprise-genai-knowledge-assistant/
├── app/
│   ├── api/
│   │   ├── fastapi_app.py           # FastAPI entry point
│   │   └── api_routes.py            # REST routes + Pydantic models
│   ├── agents/
│   │   ├── rag_agent_graph.py       # LangGraph pipeline
│   │   └── rag_agent_nodes.py       # Planner, retriever, reasoner, validator
│   ├── core/app_settings.py         # AppSettings (.env config)
│   ├── services/
│   │   ├── document_ingestion.py    # Parse uploaded files
│   │   └── chroma_vector_store.py   # ChromaDB + embeddings
│   ├── ui/
│   │   ├── knowledge_assistant_ui.py
│   │   ├── view_mode_toggle.py
│   │   └── weather.py               # Optional sidebar weather widget
│   ├── app_launcher.py              # Starts API + UI together
│   └── utils/                       # Logging, input validation
├── deploy/
│   ├── deploy_to_gke.sh             # One-command GKE deploy
│   ├── k8s/                         # Kubernetes manifests
│   └── mcp_server/                  # MCP deployment agent
├── scripts/                         # Tests and utilities
├── data/sample/                     # Demo documents
├── main.py
├── Dockerfile
├── docker-compose.yml
├── README.md
└── DOCUMENTATION.md
```


| Module                                | Key symbols                                                  |
| ------------------------------------- | ------------------------------------------------------------ |
| `app/core/app_settings.py`            | `AppSettings`, `settings`                                    |
| `app/agents/rag_agent_nodes.py`       | `RAGAgentState`, `run_planner_step`, `run_retriever_step`, … |
| `app/agents/rag_agent_graph.py`       | `build_rag_agent_graph()`, `run_document_qa_query()`         |
| `app/services/document_ingestion.py`  | `ingest_document()`                                          |
| `app/services/chroma_vector_store.py` | `ChromaVectorStore`, `chroma_vector_store`                   |
| `app/api/api_routes.py`               | `DocumentQueryRequest`, upload/query routes                  |
| `deploy/mcp_server/mcp_gke_server.py` | MCP tools: `deploy_full_pipeline`, etc.                      |


---

## 5. System Setup

### Prerequisites

- Python 3.12+
- Google API key (Gemini + Embeddings)
- 2 GB free disk space

### Step-by-Step

```bash
# 1. Clone / extract project
cd enterprise-genai-knowledge-assistant

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Set GOOGLE_API_KEY=your_key_here

# Production deployments
cp .env.production.example .env
```

**Key environment variables:**


| Variable               | Default      | Description                                                       |
| ---------------------- | ------------ | ----------------------------------------------------------------- |
| `GOOGLE_API_KEY`       | *(required)* | Google Gemini + embedding API key                                 |
| `ANONYMIZED_TELEMETRY` | `False`      | Disables ChromaDB vendor telemetry (recommended for dev and prod) |
| `CHUNK_SIZE`           | `1000`       | Text splitter chunk size                                          |
| `CHUNK_OVERLAP`        | `200`        | Overlap between chunks                                            |
| `TOP_K_RESULTS`        | `5`          | Number of chunks retrieved per query                              |
| `LOG_LEVEL`            | `INFO`       | Application log level                                             |


ChromaDB telemetry is disabled by default in `app/core/app_settings.py` and passed explicitly to all Chroma clients in `app/services/chroma_vector_store.py`. This avoids PostHog version mismatch errors in logs and is safe for production.

```bash
# 5. Launch application (single command)
python main.py

# 6. Index sample data 
python scripts/index_samples.py
```

The default launch starts the FastAPI backend in the background and opens the Streamlit landing page at [http://localhost:8501](http://localhost:8501).

### Advanced Launch

```bash
python main.py api      # FastAPI only (port 8000)
python main.py ui       # Streamlit only (port 8501)
python main.py api --reload  # API with auto-reload
```

---

## 6. API & UI Usage

### Launch

```bash
python main.py
```

Open [http://localhost:8501](http://localhost:8501) — the landing page opens in **Streamlit UI** mode by default.

### UI Design

The landing page uses an enterprise color scheme:


| Element          | Color     |
| ---------------- | --------- |
| Primary navy     | `#1B3A57` |
| Accent blue      | `#0066CC` |
| Page background  | `#F4F6F9` |
| Panel background | `#FFFFFF` |


**Layout:**

- **Top-right toggle:** Switch between Streamlit UI and API Mode
- **Left panel:** Upload documents (PDF, TXT, CSV, Excel) and view system status
- **Center panel:** "Ask a Question" search bar with **Run Agent** button

### Streamlit UI Workflow

1. Open [http://localhost:8501](http://localhost:8501)
2. **Left panel** → select files → click **Upload & Index**
3. **Center panel** → type your question → click **Run Agent**
4. View the agent response and expand **Agent Details** for plan, reasoning, and sources

### API Mode

1. Use the **top-right toggle** to switch to **API Mode**
2. View embedded Swagger docs or click **Open API Docs in New Tab**
3. Endpoints: `GET /healthcheck`, `POST /uploadDocuments`, `POST /query`

### Health Check (curl)

```bash
curl http://localhost:8000/healthcheck
```

Expected: `{"status": "ok", ...}` with HTTP 200

### Upload Documents

```bash
curl -X POST http://localhost:8000/uploadDocuments \
  -F "files=@data/sample/company_policy.txt"
```

### Query

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the leave policy for annual leave?"}'
```

### Sample Questions (after indexing sample data)

- "How many annual leave days do employees get?"
- "Which department has the highest budget?"
- "What are the pricing tiers for DocuMind AI?"
- "What were the Q4 FY2025 revenue highlights?"

---

## 7. Deployment

This section explains **how to run the application locally** (on your machine) and **externally** (on GKE with a public URL).

### Local vs External — Quick Reference


|                    | **Local**                                      | **External (GKE)**                           |
| ------------------ | ---------------------------------------------- | -------------------------------------------- |
| **Who can access** | Only you (`localhost`)                         | Anyone with the LoadBalancer URL             |
| **UI URL**         | [http://localhost:8501](http://localhost:8501) | http://`<EXTERNAL_IP>`/                      |
| **API URL**        | [http://localhost:8000](http://localhost:8000) | Internal only (not exposed publicly)         |
| **How to start**   | `python main.py` or `docker-compose up`        | `./deploy/deploy_to_gke.sh`                  |
| **Data storage**   | `data/chroma_db/` on disk                      | GKE PersistentVolume (`deploy/k8s/pvc.yaml`) |
| **API key**        | `.env` file                                    | Kubernetes Secret (from `deploy/.env`)       |


---

### Run Locally

Use local mode for development, testing, and demos on your own machine.

#### Option A — Python (recommended for development)

**Prerequisites:** Python 3.12+, Google API key

```bash
cd enterprise-genai-knowledge-assistant
python -m venv venv
source venv/bin/activate          # macOS/Linux
pip install -r requirements.txt
cp .env.example .env
# Edit .env — set GOOGLE_API_KEY=your_key_here
```

**Start the application:**

```bash
python main.py
```


| Service      | URL                                                                    | Description                                      |
| ------------ | ---------------------------------------------------------------------- | ------------------------------------------------ |
| Streamlit UI | [http://localhost:8501](http://localhost:8501)                         | Landing page — upload docs and ask questions     |
| FastAPI API  | [http://localhost:8000](http://localhost:8000)                         | REST backend (auto-started in background)        |
| Swagger docs | [http://localhost:8000/docs](http://localhost:8000/docs)               | API reference (or toggle **API Mode** in the UI) |
| Health check | [http://localhost:8000/healthcheck](http://localhost:8000/healthcheck) | Returns `{"status": "ok", ...}`                  |


** Pre-index sample documents:**

```bash
python scripts/index_samples.py
```

**Advanced launch modes:**

```bash
python main.py api              # FastAPI only (port 8000)
python main.py ui               # Streamlit only (port 8501; API must already be running)
python main.py api --reload     # API with auto-reload (development)
```

**Stop the application:** Press `Ctrl+C` in the terminal running `python main.py`.

#### Option B — Docker Compose

**Prerequisites**

1. **Docker Desktop** (macOS): [Install Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/)
  - Apple Silicon (M1/M2/M3): install the **Apple chip** build
  - Intel Mac: install the **Intel chip** build
2. **Docker Compose V2** — bundled with Docker Desktop; verify with `docker compose version`
3. **Google API key** — set in `.env` (see step 2 below)
4. **System resources** — ~4 GB free RAM recommended (ChromaDB + embeddings), ~2 GB free disk for image layers and `data/` volumes, internet access for Gemini API calls

**Verify installation**

```bash
docker --version
docker compose version
docker info    # confirms the Docker daemon is running
```

**Start the application**

```bash
cd enterprise-genai-knowledge-assistant
cp .env.example .env
# Edit .env — set GOOGLE_API_KEY=your_key_here
docker compose up --build
```


| Service      | URL                                            |
| ------------ | ---------------------------------------------- |
| Streamlit UI | [http://localhost:8501](http://localhost:8501) |
| FastAPI API  | [http://localhost:8000](http://localhost:8000) |


**Verify the deployment**

```bash
./scripts/test_docker_local.sh   # smoke test: healthcheck, upload, query
```

- Data persists in `./data/` and logs in `./logs/` via volume mounts.
- `docker-compose.yml` sets `ANONYMIZED_TELEMETRY=False`.
- **Stop:** `Ctrl+C`, then `docker compose down`.

> **Note:** Local Docker runs on your host architecture (arm64 on Apple Silicon is fine). GKE deployment requires `linux/amd64` — see [External troubleshooting](#external-troubleshooting) below.

#### Local usage workflow

1. Open [http://localhost:8501](http://localhost:8501)
2. **Left panel** → upload documents → click **Upload & Index**
3. **Center panel** → type a question → click **Run Agent**
4. View the response; expand **Agent Details** for plan, sources, and validation notes

#### Local troubleshooting


| Issue                            | Fix                                                                                              |
| -------------------------------- | ------------------------------------------------------------------------------------------------ |
| `GOOGLE_API_KEY` not configured  | Set a valid key in `.env` and restart                                                            |
| Port 8501 or 8000 already in use | Stop the other process or change ports in `main.py` / `docker-compose.yml`                       |
| UI shows API errors              | Ensure FastAPI is running (`python main.py` starts both; or run `python main.py api` separately) |
| Empty answers                    | Upload and index documents first; check `/healthcheck` for `chunk_count`                         |


---

### GKE Deployment Diagram

End-to-end path when the app runs on Google Kubernetes Engine:

```mermaid
flowchart TB
    U[User Browser] --> LB[GCP Load Balancer<br/>genai-assistant-ui :80]
    LB --> ST[Streamlit UI<br/>:8501]

    subgraph GKE["GKE Cluster — namespace: genai-assistant"]
        ST -->|API_BASE_URL<br/>127.0.0.1:8000| API[FastAPI Backend<br/>:8000 localhost]
        API --> AG[LangGraph Agent<br/>Planner → Retriever → Reasoner → Validator]
        AG --> CH[(ChromaDB<br/>PVC /app/data)]
        AG --> GEM[[Google Gemini API<br/>LLM + Embeddings]]
    end
```

**ASCII version:**

```
  User (Browser)
       │
       │  http://<EXTERNAL_IP>/
       ▼
  ┌─────────────────────────────────────┐
  │   GCP Load Balancer (Service)      │
  │   genai-assistant-ui               │
  │   port 80  →  targetPort 8501      │
  └──────────────────┬──────────────────┘
                     │
                     ▼
  ┌─────────────────────────────────────────────────────────────┐
  │                    GKE Cluster                               │
  │              namespace: genai-assistant                      │
  │  ┌───────────────────────────────────────────────────────┐  │
  │  │  Pod: genai-assistant (python main.py)                 │  │
  │  │                                                         │  │
  │  │  ┌─────────────────┐      ┌─────────────────────────┐ │  │
  │  │  │ Streamlit UI    │─────►│ FastAPI Backend         │ │  │
  │  │  │ :8501 (public)  │ POST │ :8000 (127.0.0.1 only)  │ │  │
  │  │  └─────────────────┘      └───────────┬─────────────┘ │  │
  │  │                                         │               │  │
  │  │                                         ▼               │  │
  │  │                          ┌──────────────────────────┐   │  │
  │  │                          │ Agent Pipeline           │   │  │
  │  │                          │ Planner→Retriever→       │   │  │
  │  │                          │ Reasoner→Validator       │   │  │
  │  │                          └──────┬──────────┬────────┘   │  │
  │  │                                 │          │            │  │
  │  │                                 ▼          ▼            │  │
  │  │                          ┌──────────┐  ┌─────────────┐  │  │
  │  │                          │ ChromaDB │  │ Google      │  │  │
  │  │                          │ (PVC     │  │ Gemini API  │  │  │
  │  │                          │ /app/data)│  │ (external)  │  │  │
  │  │                          └──────────┘  └─────────────┘  │  │
  │  └───────────────────────────────────────────────────────┘  │
  └─────────────────────────────────────────────────────────────┘

  Deploy path: Docker Build → Docker Hub → kubectl apply → LoadBalancer IP
```


| Component     | Manifest / config            | Notes                                    |
| ------------- | ---------------------------- | ---------------------------------------- |
| Load Balancer | `deploy/k8s/service.yaml`    | Exposes Streamlit only (port 80)         |
| GKE Pod       | `deploy/k8s/deployment.yaml` | Single container, API + UI               |
| ChromaDB      | `deploy/k8s/pvc.yaml`        | 5Gi PersistentVolume at `/app/data`      |
| Gemini        | `GOOGLE_API_KEY` K8s secret  | LLM + embeddings (external API)          |
| Deploy script | `deploy/deploy_to_gke.sh`    | Build amd64 image, push, apply manifests |


---

### Run Externally (GKE)

Use external mode to deploy the app to Google Kubernetes Engine and access it from the internet via a **LoadBalancer** public IP.

**What gets exposed:** Streamlit UI only (port 80 → container port 8501).  
**What stays internal:** FastAPI on `127.0.0.1:8000` inside the pod (the UI talks to it locally).

#### Prerequisites

- Docker, `gcloud`, and `kubectl` installed
- Docker Hub account
- GCP project with a GKE cluster
- Authenticated:

```bash
docker login
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
```

#### Step 1 — Configure deployment

```bash
cp deploy/.env.example deploy/.env
```

Edit `deploy/.env`:


| Variable              | Example                                | Required         |
| --------------------- | -------------------------------------- | ---------------- |
| `DOCKER_HUB_USERNAME` | `myuser`                               | Yes              |
| `IMAGE_NAME`          | `enterprise-genai-knowledge-assistant` | Yes              |
| `IMAGE_TAG`           | `latest`                               | Yes              |
| `GCP_PROJECT`         | `my-gcp-project`                       | Yes              |
| `GKE_CLUSTER`         | `autopilot-cluster-1`                  | Yes              |
| `GKE_ZONE`            | `us-central1-a`                        | Yes              |
| `GOOGLE_API_KEY`      | `your_key`                             | Yes (K8s secret) |
| `NAMESPACE`           | `genai-assistant`                      | No (default)     |
| `STATIC_IP`           | reserved GCP IP                        | No               |
| `INGRESS_HOST`        | `genai.example.com`                    | No               |


#### Step 2 — Deploy to GKE

**Option A — Bash script (recommended):**

```bash
./deploy/deploy_to_gke.sh
```

The script will:

1. Build the Docker image (`linux/amd64`)
2. Push to Docker Hub
3. Configure `gcloud` and `kubectl`
4. Apply Kubernetes manifests from `deploy/k8s/`
5. Wait for the LoadBalancer external IP
6. Print the public URL, e.g. `http://34.102.136.180/`

**Option B — MCP agent (from Cursor):**

```bash
python3 -m venv deploy/venv
deploy/venv/bin/pip install -r deploy/requirements-mcp.txt
```

Configure `.cursor/mcp.json` to run `deploy/venv/bin/python -m deploy.mcp_server.mcp_gke_server`.  
Enable `gke-deployment` in **Cursor Settings → MCP**, then ask in chat:  
*"Run deploy_full_pipeline to deploy the app to GKE"*

**MCP agent rules:**

- Use the existing `Dockerfile` and `requirements.txt` in the workspace root.
- Ask for any missing values before running commands.
- Prefer `deploy/.env` for API keys and credentials (never echo secrets in chat).
- Prefer `./deploy/deploy_to_gke.sh` for end-to-end deployment.

#### Step 3 — Access the application externally

After deployment completes, open the URL printed by the script:

```
http://<EXTERNAL_IP>/
```

**Get the external IP manually:**

```bash
kubectl get svc genai-assistant-ui -n genai-assistant
# or watch until IP appears:
kubectl get svc genai-assistant-ui -n genai-assistant --watch
```

**Verify it is running:**

```bash
curl http://<EXTERNAL_IP>/
kubectl get pods -n genai-assistant
kubectl rollout status deployment/genai-assistant -n genai-assistant
```

#### External usage workflow

1. Open `http://<EXTERNAL_IP>/` in a browser
2. Upload documents and ask questions (same UI as local)
3. Uploaded files and ChromaDB data persist on the GKE PersistentVolume

#### Optional — Static IP and custom domain

**Reserve a static IP** (avoids IP changes on pod restart):

```bash
gcloud compute addresses create genai-static-ip --region us-central1
gcloud compute addresses describe genai-static-ip --region us-central1 --format='get(address)'
# Add the IP to deploy/.env as STATIC_IP=<address>, then rerun:
./deploy/deploy_to_gke.sh
```

**Ingress + DNS** (production-friendly hostname):

Set `INGRESS_HOST` and `INGRESS_STATIC_IP` in `deploy/.env`, then redeploy. Point your DNS A record to the reserved IP.

#### External troubleshooting


| Issue                                                       | Fix                                                                                                                                                               |
| ----------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| External IP stays `<pending>`                               | Wait 2–5 minutes; check `kubectl get svc -n genai-assistant`                                                                                                      |
| Pod `CrashLoopBackOff`                                      | `kubectl logs -n genai-assistant deployment/genai-assistant`; verify `GOOGLE_API_KEY` secret                                                                      |
| `exec format error` / CrashLoopBackOff on Apple Silicon Mac | Rebuild with `--platform linux/amd64` via `./deploy/deploy_to_gke.sh` or manual `docker buildx build` (see below); verify with `docker buildx imagetools inspect` |
| Image pull errors                                           | Confirm image exists on Docker Hub: `docker pull <username>/<image>:<tag>`                                                                                        |
| UI loads but queries fail                                   | API runs inside the pod; check pod logs for FastAPI startup errors                                                                                                |
| Redeploy after code changes                                 | Rerun `./deploy/deploy_to_gke.sh` (builds new image and rolls out)                                                                                                |


##### Mac arm64 vs GKE linux/amd64

GKE nodes run **linux/amd64** (x86_64). When you build a Docker image on an Apple Silicon Mac without specifying a platform, Docker produces a **linux/arm64** image. That image pushes to Docker Hub successfully but **fails on GKE** with an architecture mismatch.

**Symptoms**


| Symptom                                         | Where to look                                                |
| ----------------------------------------------- | ------------------------------------------------------------ |
| Pod `CrashLoopBackOff`                          | `kubectl get pods -n genai-assistant`                        |
| `exec /usr/local/bin/python: exec format error` | `kubectl logs -n genai-assistant deployment/genai-assistant` |
| Container starts then immediately exits         | `kubectl describe pod -n genai-assistant <pod-name>`         |


**Root cause:** Image architecture is `arm64`; GKE expects `amd64`.

**Fix (recommended — use deploy script)**

The deploy script builds for the correct platform when Docker Buildx is available:

```bash
./deploy/deploy_to_gke.sh
```

Ensure Buildx is installed (included in Docker Desktop). Verify:

```bash
docker buildx version
```

**Fix (manual build + push)**

If building outside the script:

```bash
docker buildx create --use --name multiarch 2>/dev/null || docker buildx use multiarch
docker buildx build \
  --platform linux/amd64 \
  -t "${DOCKER_HUB_USERNAME}/${IMAGE_NAME}:${IMAGE_TAG}" \
  --push .
```

Then redeploy or rerun `./deploy/deploy_to_gke.sh`.

**Verify image architecture**

```bash
docker buildx imagetools inspect "${DOCKER_HUB_USERNAME}/${IMAGE_NAME}:${IMAGE_TAG}"
# Look for: Platform: linux/amd64
```

**Notes for Mac users**

- First `linux/amd64` build on Apple Silicon uses QEMU emulation and may take several minutes — this is expected.
- **Local Docker (`docker compose up`) does not need amd64** — arm64 images work fine on your Mac.
- **GKE deploy always needs linux/amd64** — only the push-to-GKE path requires cross-platform build.

---

### Deployment Pipeline Overview

```
Deploy Trigger → Build Docker Image → Push to Docker Hub → GKE Deploy → LoadBalancer
```


| Component                 | Role                                            |
| ------------------------- | ----------------------------------------------- |
| `Dockerfile`              | Defines the app image (uses `requirements.txt`) |
| `deploy/deploy_to_gke.sh` | One-command deploy script                       |
| `deploy/mcp_server/`      | MCP tools for Cursor automation                 |
| `deploy/k8s/`             | Kubernetes manifests                            |


#### MCP Tools


| Tool                       | Description                        |
| -------------------------- | ---------------------------------- |
| `login_docker_hub`         | Authenticate with Docker Hub       |
| `build_docker_image`       | Build and tag image for Docker Hub |
| `push_image_to_docker_hub` | Push image to Docker Hub           |
| `deploy_to_gke`            | Apply K8s manifests and roll out   |
| `expose_via_load_balancer` | Wait for external IP               |
| `deploy_full_pipeline`     | Run all steps end-to-end           |


#### Kubernetes Manifests (`deploy/k8s/`)


| File              | Purpose                                       |
| ----------------- | --------------------------------------------- |
| `namespace.yaml`  | `genai-assistant` namespace                   |
| `pvc.yaml`        | 5Gi volume for ChromaDB + uploads             |
| `deployment.yaml` | App pod (API :8000 internal, UI :8501)        |
| `service.yaml`    | LoadBalancer port 80 → Streamlit :8501        |
| `ingress.yaml`    | Optional Ingress (when `INGRESS_HOST` is set) |


The `GOOGLE_API_KEY` Kubernetes secret is created at deploy time by `deploy_to_gke.sh` via `kubectl create secret` (not stored as a manifest file).

#### Production Environment Variables

For any production server (local Docker or GKE), keep `ANONYMIZED_TELEMETRY=False`. Copy the production template if needed:

```bash
cp .env.production.example .env
# Set GOOGLE_API_KEY, API_BASE_URL, and other values
```

On GKE, `API_BASE_URL` is set to `http://127.0.0.1:8000` inside the pod automatically.

---

## 8. Reliability & Safety Controls


| Control              | Implementation                                                 |
| -------------------- | -------------------------------------------------------------- |
| Input validation     | File type whitelist, max 10 MB, non-empty query (3–2000 chars) |
| Data validation      | Reject empty/too-short extracted text                          |
| Data cleaning        | Whitespace normalization, null-byte removal                    |
| Duplicate prevention | MD5 hash + `check_existing_document()`                         |
| Error handling       | Try/except in API routes with HTTP error codes                 |
| Logging              | File + console logging via `app/utils/app_logging.py`          |
| Output guardrails    | Validator checks empty answers, unsafe patterns                |
| Grounding            | LLM instructed to answer ONLY from provided context            |
| Health monitoring    | `/healthcheck` endpoint with chunk count + API key status      |


---

## 9. Limitations

1. **Single-machine ChromaDB** — not horizontally scalable without external vector DB (e.g., Pinecone)
2. **Google API dependency** — requires internet and valid API key; rate limits apply
3. **PDF quality** — scanned/image PDFs without OCR will yield poor text extraction
4. **No authentication** — API is open; production needs auth (OAuth, API keys)
5. **English-focused** — no explicit multi-language support
6. **Synchronous processing** — large file uploads block the request; async queue recommended for production
7. **Basic validation** — validator uses heuristics, not a separate LLM judge
8. **Memory usage** — large Excel files loaded fully into memory

---

## 10. Challenges Faced


| Challenge                           | Resolution                                                           |
| ----------------------------------- | -------------------------------------------------------------------- |
| Chunking strategy for mixed formats | Used RecursiveCharacterTextSplitter with semantic separators         |
| Duplicate document uploads          | MD5 hash metadata + `check_existing_document()`                      |
| Hallucination risk                  | Strict system prompt + validator node + "no context" fallback        |
| PDF text extraction quality         | pypdf with per-page extraction and cleaning                          |
| Agent orchestration complexity      | LangGraph StateGraph for clear node separation                       |
| Embedding model compatibility       | Standardized on Google text-embedding-004 via langchain-google-genai |


---

## 11. Assumptions & Security

### Assumptions

- Users upload business documents they have rights to process
- Google Gemini API is available and within quota
- Documents are primarily text-based (not scanned images)
- Single-tenant deployment (one knowledge base per instance)

### Security Considerations

- **API keys** stored in `.env`, never committed to git
- **ChromaDB telemetry disabled** — `ANONYMIZED_TELEMETRY=False` (default); no outbound vendor analytics in dev or prod
- **File type whitelist** prevents executable uploads
- **File size limits** prevent denial-of-service via large uploads
- **Output validation** reduces prompt injection impact
- **CORS** enabled for development; restrict origins in production
- **HTTPS** required in production deployment
- **Data at rest** — ChromaDB stored locally; encrypt volume in cloud deployments

---

## 12. Enterprise Productionization Roadmap

This section defines the **next steps** required to elevate the current containerized proof-of-concept into a **highly available, compliance-ready, enterprise-grade application** aligned with industry standards. The capstone implementation is intentionally scoped for learning and demonstration. Production deployment at scale requires the migrations and controls described below.

### Current State vs. Enterprise Target


| Dimension          | Current (Capstone)                                                                        | Enterprise Target                                                                              |
| ------------------ | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| LLM / Embeddings   | Google AI Studio API key via `GOOGLE_API_KEY` in `app/core/app_settings.py`               | Google Vertex AI with enterprise contract, Workload Identity, and no consumer-tier rate limits |
| Vector store       | Single-instance on-disk ChromaDB (`data/chroma_db/`)                                      | Distributed, HA vector DB cluster (Qdrant or Milvus on Kubernetes)                             |
| Document ingestion | Synchronous — parse, chunk, embed, and persist inside the `/uploadDocuments` HTTP request | Asynchronous job queue with background workers and real-time job status                        |
| Authentication     | None — API and UI are open                                                                | OAuth 2.0 / OIDC SSO (Okta, Microsoft Entra ID, Ping Identity)                                 |
| Edge security      | Streamlit exposed directly via LoadBalancer / Ingress; CORS `allow_origins=["*"]`         | API Gateway + NGINX reverse proxy, TLS termination, WAF, rate limiting                         |
| Deployment         | Single pod (API + UI combined), `replicas: 1`                                             | Split services, horizontal pod autoscaling, multi-AZ                                           |
| Observability      | File + console logging                                                                    | Centralized logs, metrics (Prometheus), distributed tracing, audit trail                       |
| Tenancy            | Single-tenant (one knowledge base per instance)                                           | Multi-tenant with per-team document isolation and ACLs                                         |
| Compliance         | Basic input/output guardrails                                                             | GDPR/CCPA data retention, right-to-delete, SOC 2–aligned controls                              |
