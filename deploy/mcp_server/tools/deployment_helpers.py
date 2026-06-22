"""Shared helpers for deployment MCP tools."""

import json
import subprocess
from datetime import datetime, timezone
from typing import Any


def utc_timestamp_tag() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def run_command(cmd: list[str], cwd: str | None = None, timeout: int = 600) -> dict[str, Any]:
    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return {
        "command": " ".join(cmd),
        "returncode": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }


def tool_result(
    *,
    status: str,
    step: str,
    message: str,
    **extra: Any,
) -> str:
    payload = {
        "status": status,
        "step": step,
        "message": message,
        **extra,
    }
    return json.dumps(payload, indent=2)


def success(step: str, message: str, **extra: Any) -> str:
    return tool_result(status="success", step=step, message=message, **extra)


def error(step: str, message: str, **extra: Any) -> str:
    return tool_result(status="error", step=step, message=message, **extra)
