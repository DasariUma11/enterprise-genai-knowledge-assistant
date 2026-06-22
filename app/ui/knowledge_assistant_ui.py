"""Enterprise GenAI Knowledge Assistant — Streamlit UI."""

import json
import time
from datetime import datetime

import requests
import streamlit as st
import streamlit.components.v1 as components

from app.core.app_settings import settings
from app.ui.view_mode_toggle import init_view_mode, render_mode_toggle
from app.ui.styles import inject_styles
from app.ui.weather import render_weather_widget

API_BASE_URL = settings.api_base_url.rstrip("/")

st.set_page_config(
    page_title=settings.app_name,
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_view_mode()
if "query_history" not in st.session_state:
    st.session_state.query_history = []
if "last_response" not in st.session_state:
    st.session_state.last_response = None
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

st.markdown(inject_styles(st.session_state.dark_mode), unsafe_allow_html=True)


def fetch_health() -> dict:
    try:
        response = requests.get(f"{API_BASE_URL}/healthcheck", timeout=5)
        return response.json()
    except requests.RequestException:
        return {}


def _confidence_label(data: dict) -> str:
    if data.get("validated") and data.get("chunks_retrieved", 0) > 0:
        return "High"
    if data.get("validated"):
        return "Medium"
    return "Low"


def render_sidebar(health: dict):
    st.markdown("### Sessions")
    chunks = health.get("total_chunks", 0) if health else 0
    st.markdown(
        f'<span class="doc-badge">{chunks} chunks indexed</span>',
        unsafe_allow_html=True,
    )

    if health and health.get("status") == "ok":
        st.markdown('<span class="status-ok">System Online</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-error">API Offline</span>', unsafe_allow_html=True)

    if health and not health.get("api_key_configured"):
        st.markdown('<span class="status-warn">API Key Not Set</span>', unsafe_allow_html=True)

    st.divider()
    st.markdown("**Recent Queries**")
    if st.session_state.query_history:
        for i, q in enumerate(reversed(st.session_state.query_history[-8:]), 1):
            st.caption(f"{i}. {q[:60]}{'…' if len(q) > 60 else ''}")
    else:
        st.caption("No queries yet.")

    st.divider()
    st.session_state.dark_mode = st.toggle("Dark Mode", value=st.session_state.dark_mode)
    render_weather_widget()


def render_top_bar():
    """Single top navigation row: title left, WEB|API toggle right."""
    with st.container(border=True):
        st.markdown('<div class="top-bar-marker"></div>', unsafe_allow_html=True)
        left, right = st.columns([4, 1.2])
        with left:
            st.markdown(
                f"""
                <div class="top-bar-brand">
                    <div class="brand-logo">AI</div>
                    <div>
                        <div class="top-bar-title">{settings.app_name}</div>
                        <div class="top-bar-subtitle">Enterprise Agentic RAG · Web &amp; API Mode</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with right:
            render_mode_toggle()


def render_upload_card(health: dict):
    st.markdown(
        """
        <div class="card-header">📄 Upload Documents</div>
        <div class="card-divider"></div>
        <div class="format-tags">PDF · TXT · CSV · Excel (XLSX/XLS)</div>
        """,
        unsafe_allow_html=True,
    )
    uploaded_files = st.file_uploader(
        "Drag & drop files here",
        type=["pdf", "txt", "csv", "xlsx", "xls"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )
    if st.button("Upload Files", type="primary", disabled=not uploaded_files, use_container_width=True):
        files = [("files", (f.name, f.getvalue(), f.type)) for f in uploaded_files]
        try:
            response = requests.post(f"{API_BASE_URL}/uploadDocuments", files=files, timeout=120)
            if response.status_code == 200:
                data = response.json()
                st.success(data.get("message", "Upload complete."))
                for result in data.get("results", []):
                    st.write(f"**{result['filename']}** — {result['status']}")
            else:
                st.error(f"Upload failed: {response.json().get('detail', response.text)}")
        except requests.RequestException as exc:
            st.error(f"Could not reach API: {exc}")


def render_query_card():
    st.markdown(
        """
        <div class="card-header">💬 Ask a Question</div>
        <div class="card-divider"></div>
        """,
        unsafe_allow_html=True,
    )
    question = st.text_area(
        "Question",
        placeholder="Ask anything about your uploaded documents…",
        height=160,
        label_visibility="collapsed",
        key="question_input",
    )
    if st.button("Ask Question", type="primary", disabled=not question.strip(), use_container_width=True):
        start = time.perf_counter()
        try:
            with st.spinner("Agent is planning, retrieving, and reasoning…"):
                response = requests.post(
                    f"{API_BASE_URL}/query",
                    json={"question": question},
                    timeout=120,
                )
            elapsed = round(time.perf_counter() - start, 2)
            if response.status_code == 200:
                data = response.json()
                data["processing_time_s"] = elapsed
                st.session_state.last_response = data
                if question not in st.session_state.query_history:
                    st.session_state.query_history.append(question)
                if len(st.session_state.query_history) > 20:
                    st.session_state.query_history = st.session_state.query_history[-20:]
            else:
                st.error(f"Query failed: {response.json().get('detail', response.text)}")
        except requests.RequestException as exc:
            st.error(f"Could not reach API: {exc}")


def render_response_area():
    """Full-width response panel below the workspace."""
    st.markdown('<div class="response-area-marker"></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(
            """
            <div class="card-header">🤖 Response Area</div>
            <div class="card-divider"></div>
            """,
            unsafe_allow_html=True,
        )
        data = st.session_state.last_response
        if not data:
            st.info("Ask a question above to see the AI response, sources, and confidence score.")
            return

        st.markdown("**AI Response**")
        st.write(data.get("answer", ""))

        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**Sources Referenced**")
            sources = data.get("sources", [])
            if sources:
                for src in sources:
                    st.markdown(f"- `{src}`")
            else:
                st.caption("None")
        with col2:
            st.markdown("**Confidence Score**")
            conf = _confidence_label(data)
            css = {"High": "conf-high", "Medium": "conf-medium", "Low": "conf-low"}[conf]
            st.markdown(f'<span class="{css}">{conf}</span>', unsafe_allow_html=True)
            st.caption(f"Validated: {data.get('validated', False)}")
        with col3:
            st.markdown("**Processing Time**")
            st.markdown(f"`{data.get('processing_time_s', '—')}s`")
            st.caption(f"Chunks: {data.get('chunks_retrieved', 0)}")

        st.download_button(
            label="Download Response",
            data=json.dumps(data, indent=2),
            file_name=f"response_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
        )

        with st.expander("Agent Details"):
            st.markdown(f"**Plan:** {data.get('plan', '')}")
            st.markdown(f"**Reasoning:** {data.get('reasoning', '')}")
            st.markdown(f"**Notes:** {data.get('validation_notes', '')}")


def render_web_mode(health: dict):
    st.markdown('<div class="workspace-marker"></div>', unsafe_allow_html=True)
    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            render_upload_card(health)
    with right:
        with st.container(border=True):
            render_query_card()
    render_response_area()


def render_api_mode():
    st.markdown('<div class="api-mode-marker"></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(
            """
            <div class="card-header">🔌 API Endpoints</div>
            <div class="card-divider"></div>
            <div class="card-subtitle">Programmatic access via FastAPI Gateway</div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="api-endpoint"><span class="api-method-get">GET</span>  /healthcheck</div>
            <div class="api-endpoint"><span class="api-method-post">POST</span> /uploadDocuments</div>
            <div class="api-endpoint"><span class="api-method-post">POST</span> /query</div>
            """,
            unsafe_allow_html=True,
        )
        st.link_button("Open Swagger Docs", f"{API_BASE_URL}/docs", use_container_width=False)

    components.iframe(f"{API_BASE_URL}/docs", height=680, scrolling=True)


health = fetch_health()

with st.sidebar:
    render_sidebar(health)

render_top_bar()

if st.session_state.view_mode == "API Mode":
    render_api_mode()
else:
    render_web_mode(health)
