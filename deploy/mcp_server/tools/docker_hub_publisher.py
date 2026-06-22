"""Docker Hub and GKE authentication tools for the deployment MCP agent."""

import json
import subprocess

from deploy.mcp_server.deployment_settings import settings
from deploy.mcp_server.tools.deployment_helpers import error, run_command, success


def login_docker_hub() -> str:
    """Authenticate with Docker Hub using env password or existing session."""
    if not settings.docker_hub_username:
        return error("login_docker_hub", "DOCKER_HUB_USERNAME is not set")

    if settings.docker_password:
        result = subprocess.run(
            [
                "docker", "login",
                "--username", settings.docker_hub_username,
                "--password-stdin",
            ],
            input=settings.docker_password,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        output = {
            "command": "docker login --password-stdin",
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
    else:
        result = run_command(["docker", "login"], timeout=300)
        output = result

    if output["returncode"] != 0:
        return error(
            "login_docker_hub",
            "Docker Hub login failed",
            output=output,
        )

    return success("login_docker_hub", "Docker Hub login successful", output=output)


def push_image_to_docker_hub(image_tag: str) -> str:
    """Push a built Docker image to Docker Hub."""
    missing = settings.validate_required()
    if missing:
        return error(
            "push_image_to_docker_hub",
            f"Missing required configuration: {', '.join(missing)}",
        )

    if not image_tag:
        return error("push_image_to_docker_hub", "image_tag is required")

    login_result = login_docker_hub()
    if json.loads(login_result).get("status") != "success":
        return login_result.replace("login_docker_hub", "push_image_to_docker_hub", 1)

    push = run_command(["docker", "push", image_tag], timeout=1800)
    if push["returncode"] != 0:
        return error(
            "push_image_to_docker_hub",
            "Docker push to Docker Hub failed",
            image_tag=image_tag,
            output=push,
        )

    return success(
        "push_image_to_docker_hub",
        f"Pushed image to Docker Hub: {image_tag}",
        image_tag=image_tag,
        output=push,
    )


def configure_gke_auth() -> dict:
    """Configure gcloud project and kubectl credentials for GKE."""
    steps: list[dict] = []

    project = run_command(
        ["gcloud", "config", "set", "project", settings.gcp_project_id],
        timeout=60,
    )
    steps.append(project)
    if project["returncode"] != 0:
        return {"returncode": 1, "steps": steps, "message": "Failed to set gcloud project"}

    docker_auth = run_command(["gcloud", "auth", "configure-docker", "--quiet"], timeout=120)
    steps.append(docker_auth)

    plugin_check = run_command(["gcloud", "components", "list"], timeout=60)
    if "gke-gcloud-auth-plugin" in plugin_check.get("stdout", ""):
        plugin_config = run_command(
            ["gcloud", "config", "set", "container/use_gke_gcloud_auth_plugin", "true"],
            timeout=30,
        )
        steps.append(plugin_config)

    return {"returncode": 0, "steps": steps}


def get_cluster_credentials() -> dict:
    auth = configure_gke_auth()
    if auth["returncode"] != 0:
        return {
            "returncode": 1,
            "stdout": "",
            "stderr": auth.get("message", "GKE auth configuration failed"),
            "command": "configure_gke_auth",
        }

    return run_command(
        [
            "gcloud", "container", "clusters", "get-credentials",
            settings.gke_cluster_name,
            "--location", settings.gke_location,
            "--project", settings.gcp_project_id,
        ],
        timeout=120,
    )
