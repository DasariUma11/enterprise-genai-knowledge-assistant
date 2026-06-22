"""WEB | API mode toggle — enterprise segmented control."""

import streamlit as st


def init_view_mode() -> None:
    if "view_mode" not in st.session_state:
        st.session_state.view_mode = "Web UI"
    if "mode_seg" not in st.session_state:
        st.session_state.mode_seg = (
            "API" if st.session_state.view_mode == "API Mode" else "WEB"
        )


def render_mode_toggle() -> None:
    """Horizontal WEB | API segmented toggle."""
    st.markdown('<div class="mode-toggle-marker"></div>', unsafe_allow_html=True)
    choice = st.radio(
        "Mode",
        options=["WEB", "API"],
        horizontal=True,
        label_visibility="collapsed",
        key="mode_seg",
    )
    st.session_state.view_mode = "API Mode" if choice == "API" else "Web UI"
