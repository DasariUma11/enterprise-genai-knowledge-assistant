"""MCP deployment orchestration server for GKE via Docker Hub."""

from mcp.server.fastmcp import FastMCP

from deploy.mcp_server.tools.docker_hub_publisher import (
    login_docker_hub as _login_docker_hub,
    push_image_to_docker_hub as _push_image_to_docker_hub,
)
from deploy.mcp_server.tools.docker_image_builder import build_docker_image as _build_docker_image
from deploy.mcp_server.tools.gke_kubernetes_deployer import (
    deploy_to_gke as _deploy_to_gke,
    expose_via_load_balancer as _expose_via_load_balancer,
)
from deploy.mcp_server.tools.full_deployment_pipeline import deploy_full_pipeline as _deploy_full_pipeline

mcp = FastMCP(
    "gke-deployment",
    instructions=(
        "Deployment orchestration agent for the Enterprise GenAI Knowledge Assistant. "
        "Builds Docker images, pushes to Docker Hub, deploys to GKE, "
        "and exposes the Streamlit UI via a LoadBalancer. "
        "See DOCUMENTATION.md section 7 for the full GKE deployment workflow."
    ),
)


@mcp.tool()
def login_docker_hub() -> str:
    """Authenticate with Docker Hub using DOCKER_PASSWORD or an existing session."""
    return _login_docker_hub()


@mcp.tool()
def build_docker_image(tag: str | None = None) -> str:
    """Build the application Docker image and tag it for Docker Hub.

    Args:
        tag: Optional image tag (defaults to IMAGE_TAG from config).
    """
    return _build_docker_image(tag=tag)


@mcp.tool()
def push_image_to_docker_hub(image_tag: str) -> str:
    """Push a built Docker image to Docker Hub.

    Args:
        image_tag: Full image tag returned by build_docker_image.
    """
    return _push_image_to_docker_hub(image_tag)


@mcp.tool()
def deploy_to_gke(image_tag: str) -> str:
    """Deploy the application to GKE using Kubernetes manifests.

    Args:
        image_tag: Full Docker Hub image tag to deploy.
    """
    return _deploy_to_gke(image_tag)


@mcp.tool()
def expose_via_load_balancer(timeout_seconds: int = 300) -> str:
    """Wait for the LoadBalancer external IP and return the public URL.

    Args:
        timeout_seconds: Max seconds to wait for an external IP.
    """
    return _expose_via_load_balancer(timeout_seconds=timeout_seconds)


@mcp.tool()
def deploy_full_pipeline(tag: str | None = None) -> str:
    """Run the full deployment pipeline: build, push to Docker Hub, deploy, and expose.

    Args:
        tag: Optional image tag (defaults to IMAGE_TAG from config).
    """
    return _deploy_full_pipeline(tag=tag)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
