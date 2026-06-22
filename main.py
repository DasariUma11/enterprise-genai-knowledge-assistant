"""
Enterprise GenAI Knowledge Assistant - Main Entry Point

Usage:
    python main.py              # Start API + Streamlit UI (default)
    python main.py api          # Start FastAPI server only (port 8000)
    python main.py ui           # Start Streamlit UI only (port 8501)
    python main.py api --reload # Start API with auto-reload (dev)
"""

import argparse
import subprocess
import sys
from pathlib import Path

from app.app_launcher import launch_default

BASE_DIR = Path(__file__).resolve().parent


def start_api(reload: bool = False) -> None:
    cmd = [
        sys.executable, "-m", "uvicorn",
        "app.api.fastapi_app:app",
        "--host", "0.0.0.0",
        "--port", "8000",
    ]
    if reload:
        cmd.append("--reload")
    subprocess.run(cmd, cwd=BASE_DIR)


def start_ui() -> None:
    cmd = [
        sys.executable, "-m", "streamlit", "run",
        "app/ui/knowledge_assistant_ui.py",
        "--server.port", "8501",
        "--server.address", "0.0.0.0",
    ]
    subprocess.run(cmd, cwd=BASE_DIR)


def main() -> None:
    parser = argparse.ArgumentParser(description="Enterprise GenAI Knowledge Assistant")
    parser.add_argument(
        "mode",
        nargs="?",
        default="default",
        choices=["default", "api", "ui"],
        help="Run mode: default (API+UI), api, or ui",
    )
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for API (dev only)")
    args = parser.parse_args()

    if args.mode == "api":
        start_api(reload=args.reload)
    elif args.mode == "ui":
        start_ui()
    else:
        sys.exit(launch_default(reload=args.reload))


if __name__ == "__main__":
    main()
