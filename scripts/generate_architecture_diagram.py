#!/usr/bin/env python3
"""Generate the Enterprise GenAI Knowledge Assistant architecture diagram (PNG + PDF)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "docs"
OUTPUT_PNG = OUTPUT_DIR / "architecture_diagram.png"
OUTPUT_PDF = OUTPUT_DIR / "architecture_diagram.pdf"

# Canvas
W, H = 22, 14
fig, ax = plt.subplots(figsize=(W, H), dpi=150)
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
fig.patch.set_facecolor("#f8fafc")

# Helpers
def box(x, y, w, h, face, edge, lw=2, linestyle="-", alpha=1.0, zorder=2):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.15",
        facecolor=face,
        edgecolor=edge,
        linewidth=lw,
        linestyle=linestyle,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def text(x, y, s, size=9, weight="normal", color="#1e293b", ha="center", va="center", zorder=5):
    ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha=ha, va=va, zorder=zorder)


def arrow(x1, y1, x2, y2, color="#2563eb", style="-", lw=1.8, label=None, label_offset=(0, 0)):
    linestyle = "solid" if style == "-" else "dashed"
    arr = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle="-|>",
        mutation_scale=14,
        linewidth=lw,
        color=color,
        linestyle=linestyle,
        zorder=3,
    )
    ax.add_patch(arr)
    if label:
        mx, my = (x1 + x2) / 2 + label_offset[0], (y1 + y2) / 2 + label_offset[1]
        text(mx, my, label, size=7.5, color=color, weight="bold")


# 1. System boundary
boundary = FancyBboxPatch(
    (0.35, 0.35),
    W - 0.7,
    H - 0.7,
    boxstyle="round,pad=0.02,rounding_size=0.2",
    facecolor="none",
    edgecolor="#1d4ed8",
    linewidth=2.5,
    linestyle=(0, (8, 4)),
    zorder=1,
)
ax.add_patch(boundary)
text(W / 2, H - 0.65, "1. SYSTEM ISOLATION BOUNDARY: DOCKER CONTAINER", size=11, weight="bold", color="#1d4ed8")
text(2.2, H - 1.05, "[Docker] Container Runtime", size=9, ha="left")
text(6.2, H - 1.05, "Host Blueprint: python:3.12-slim-bookworm", size=9, ha="left")
text(13.0, H - 1.05, "Runtime Context: .env Config Parameters", size=9, ha="left")

# 2. Presentation layer
box(0.8, 10.0, 20.4, 2.35, "#f3e8ff", "#7c3aed", lw=2.5)
text(W / 2, 12.05, "2. PRESENTATION & SESSION ENGINE: STREAMLIT + FASTAPI", size=11, weight="bold", color="#6d28d9")

# 2A Ingestion sidebar
box(1.2, 10.25, 5.8, 1.75, "#ffffff", "#a78bfa", lw=1.8)
text(4.1, 11.55, "A. INGESTION SIDEBAR", size=9, weight="bold", color="#5b21b6")
text(4.1, 11.15, "PDF  TXT  CSV  XLSX  XLS", size=8.5, color="#4c1d95")
text(4.1, 10.75, "Upload & Index  •  System Status", size=7.5, color="#6b7280")

# 2B Chat / API
box(7.5, 10.25, 13.3, 1.75, "#ffffff", "#a78bfa", lw=1.8)
text(14.15, 11.55, "B. QUERY INPUT STREAM  |  API MODE TOGGLE", size=9, weight="bold", color="#5b21b6")
text(14.15, 11.05, "┌──────────────────────────────────────┐  [Run Agent]", size=8, color="#374151")
text(14.15, 10.7, "│  Type your question...               │  Swagger /docs", size=8, color="#6b7280")

arrow(4.1, 10.25, 4.1, 9.55, label="Raw Byte Payload", label_offset=(1.4, 0))
arrow(14.15, 10.25, 11.5, 7.85, label="Natural Query Text", label_offset=(1.8, 0.3))

# 3. Parsing engine
box(1.0, 8.35, 5.2, 1.2, "#fef9c3", "#ca8a04", lw=2)
text(3.1, 9.2, "3. PARSING ENGINE", size=9, weight="bold", color="#854d0e")
text(3.1, 8.85, "document_ingestion.py", size=8, color="#92400e")
text(3.1, 8.55, "PDF/TXT/CSV/Excel extract • hashlib.md5() signatures", size=7.2, color="#78716c")

# 4. Data structuring
box(1.0, 6.85, 5.2, 1.2, "#ede9fe", "#7c3aed", lw=2)
text(3.1, 7.7, "4. DATA STRUCTURING", size=9, weight="bold", color="#5b21b6")
text(3.1, 7.35, "chroma_vector_store.py", size=8, color="#6d28d9")
text(3.1, 7.05, "Recursive splitter • check_existing_document()", size=7.2, color="#6b7280")

arrow(3.1, 8.35, 3.1, 8.05, color="#ca8a04", label="Aggregated Clean Text", label_offset=(1.5, 0))

# 5. Embedding pipeline
box(1.0, 5.35, 5.2, 1.2, "#ffffff", "#1f2937", lw=2)
text(3.1, 6.2, "5. VECTOR EMBEDDING PIPELINE", size=8.5, weight="bold")
text(3.1, 5.85, "Google gemini-embedding-001 API", size=8, color="#374151")
text(3.1, 5.55, "768-dim dense vectors", size=7.2, color="#6b7280")

arrow(3.1, 6.85, 3.1, 6.55, color="#7c3aed", label="1000-char Chunks", label_offset=(1.3, 0))

# 6. ChromaDB
box(1.0, 3.85, 5.2, 1.2, "#ffedd5", "#ea580c", lw=2)
text(3.1, 4.7, "6. KNOWLEDGE STORAGE: ChromaDB", size=8.5, weight="bold", color="#c2410c")
text(3.1, 4.35, "On-disk persistence • version_hash metadata", size=7.5, color="#9a3412")
text(3.1, 4.05, "data/chroma_db/", size=7.2, color="#78716c")

arrow(3.1, 5.35, 3.1, 5.05, color="#1f2937", label="768-Dim Vectors", label_offset=(1.2, 0))

# Reliability layer strip
box(7.0, 8.35, 5.5, 1.2, "#ecfdf5", "#059669", lw=1.8)
text(9.75, 9.15, "RELIABILITY & SAFETY LAYER", size=8.5, weight="bold", color="#047857")
text(9.75, 8.75, "input_validators • output guardrails • app_logging", size=7.2, color="#065f46")

# 7. LangGraph orchestration
box(6.8, 3.6, 8.6, 4.45, "#dbeafe", "#2563eb", lw=2.5)
text(11.1, 7.75, "7. STATE ORCHESTRATION GRAPH: LangGraph", size=10, weight="bold", color="#1d4ed8")
text(11.1, 7.4, "rag_agent_graph.py", size=8.5, color="#1e40af")

# Internal nodes
node_specs = [
    (7.2, 6.55, 2.0, 0.75, "#dcfce7", "#16a34a", "PLANNER\nNODE"),
    (9.5, 6.55, 2.0, 0.75, "#dbeafe", "#2563eb", "RETRIEVER\nNODE"),
    (11.8, 6.55, 2.4, 0.75, "#fef9c3", "#ca8a04", "REASONER\nNODE"),
    (14.5, 6.55, 2.0, 0.75, "#ede9fe", "#7c3aed", "VALIDATOR\nNODE"),
    (12.3, 5.35, 2.4, 0.75, "#f3e8ff", "#9333ea", "STATE\nINCREMENTER"),
]
for nx, ny, nw, nh, nf, ne, label in node_specs:
    box(nx, ny, nw, nh, nf, ne, lw=1.5)
    text(nx + nw / 2, ny + nh / 2, label, size=7.5, weight="bold")

# Node flow arrows
arrow(9.2, 6.92, 9.5, 6.92, lw=1.4)
arrow(11.5, 6.92, 11.8, 6.92, lw=1.4)
arrow(14.2, 6.92, 14.5, 6.92, lw=1.4)
arrow(13.0, 6.55, 13.5, 6.1, lw=1.4)
arrow(6.1, 4.45, 8.2, 6.55, color="#16a34a", lw=1.6, label="(Queries)", label_offset=(-0.5, 0.2))

# FastAPI bridge
box(7.2, 4.0, 6.8, 0.9, "#ffffff", "#64748b", lw=1.5)
text(10.6, 4.45, "FastAPI Backend  •  POST /uploadDocuments  •  POST /query", size=7.5, color="#334155")

# 8. Reasoning core
box(16.2, 6.2, 5.2, 1.5, "#ffffff", "#1f2937", lw=2)
text(18.8, 7.35, "8. REASONING CORE", size=9, weight="bold")
text(18.8, 6.95, "Google Gemini 2.5 Flash", size=8.5, color="#374151")
text(18.8, 6.55, "Grounded response generation", size=7.2, color="#6b7280")

arrow(16.5, 6.92, 16.2, 6.92, lw=1.8)

# 9. Logging / telemetry
box(16.2, 4.5, 5.2, 1.3, "#fee2e2", "#dc2626", lw=2, linestyle="--")
text(18.8, 5.55, "9. CENTRALIZED LOGGING", size=9, weight="bold", color="#b91c1c")
text(18.8, 5.15, "app_logging.py  •  logs/app.log", size=7.5, color="#991b1b")
text(18.8, 4.8, "Node status • latency • error traces", size=7.2, color="#78716c")

arrow(13.5, 5.35, 16.2, 5.1, color="#dc2626", style="--", lw=1.5)

# 10. Screen portal
box(16.2, 2.2, 5.2, 1.8, "#14532d", "#166534", lw=2.5)
text(18.8, 3.55, "10. SCREEN PORTAL RENDERING", size=9, weight="bold", color="#bbf7d0")
text(18.8, 3.1, "Streamlit appends responses to", size=7.5, color="#86efac")
text(18.8, 2.75, "st.session_state.query_history", size=7.5, color="#86efac", weight="bold")
text(18.8, 2.4, "Assistant response...", size=8, color="#d1fae5")

arrow(18.8, 6.2, 18.8, 4.0, lw=2)

# Optional deployment footer
box(0.8, 0.7, 20.4, 1.5, "#ecfdf5", "#059669", lw=1.8, linestyle="--")
text(W / 2, 1.75, "OPTIONAL DEPLOYMENT PIPELINE (GCP)", size=9, weight="bold", color="#047857")
text(W / 2, 1.25, "Docker Build  →  Docker Hub  →  GKE  →  Load Balancer  •  MCP Deployment Agent", size=7.5, color="#065f46")

# Title
text(W / 2, 13.55, "Enterprise GenAI Knowledge Assistant — Technical Architecture", size=13, weight="bold", color="#0f172a")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
fig.savefig(OUTPUT_PNG, bbox_inches="tight", facecolor=fig.get_facecolor(), dpi=200)
fig.savefig(OUTPUT_PDF, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close(fig)

print(f"PNG: {OUTPUT_PNG}")
print(f"PDF: {OUTPUT_PDF}")
