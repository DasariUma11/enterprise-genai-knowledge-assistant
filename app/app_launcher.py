"""Orchestrates API + Streamlit startup for single-command launch."""

import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parents[1]
API_URL = "http://127.0.0.1:8000/healthcheck"
MAX_WAIT_SECONDS = 30


def _api_cmd(reload: bool = False) -> list:
    cmd = [
        sys.executable, "-m", "uvicorn",
        "app.api.fastapi_app:app",
        "--host", "0.0.0.0",
        "--port", "8000",
    ]
    if reload:
        cmd.append("--reload")
    return cmd


def _ui_cmd() -> list:
    return [
        sys.executable, "-m", "streamlit", "run",
        "app/ui/knowledge_assistant_ui.py",
        "--server.port", "8501",
        "--server.address", "0.0.0.0",
    ]


def wait_for_api(timeout: int = MAX_WAIT_SECONDS) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(API_URL, timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.5)
    return False


def start_api_background(reload: bool = False) -> subprocess.Popen:
    return subprocess.Popen(_api_cmd(reload), cwd=BASE_DIR)


def start_ui_foreground() -> int:
    result = subprocess.run(_ui_cmd(), cwd=BASE_DIR)
    return result.returncode


def launch_default(reload: bool = False) -> int:
    """Start API in background, then Streamlit in foreground. Shut down API on exit."""
    api_process: Optional[subprocess.Popen] = None
    try:
        api_process = start_api_background(reload=reload)
        if not wait_for_api():
            print("ERROR: API server did not become ready in time.", file=sys.stderr)
            return 1
        return start_ui_foreground()
    finally:
        if api_process is not None:
            api_process.terminate()
            try:
                api_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                api_process.kill()
