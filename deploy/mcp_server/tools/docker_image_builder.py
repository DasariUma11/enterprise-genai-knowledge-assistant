"""Docker build tools for the deployment MCP agent."""

from deploy.mcp_server.deployment_settings import settings
from deploy.mcp_server.tools.deployment_helpers import error, run_command, success


def _verify_build_context() -> str | None:
    root = settings.project_root
    dockerfile = root / "Dockerfile"
    requirements = root / "requirements.txt"
    if not dockerfile.exists():
        return "Dockerfile not found in project root"
    if not requirements.exists():
        return "requirements.txt not found in project root"
    return None


def _buildx_available() -> bool:
    result = run_command(["docker", "buildx", "version"], timeout=30)
    return result["returncode"] == 0


def build_docker_image(tag: str | None = None, push: bool = False) -> str:
    """Build the application Docker image and tag it for Docker Hub."""
    missing = settings.validate_required()
    if missing:
        return error(
            "build_docker_image",
            f"Missing required configuration: {', '.join(missing)}",
        )

    context_error = _verify_build_context()
    if context_error:
        return error("build_docker_image", context_error)

    deploy_tag = settings.resolve_deploy_tag(tag)
    full_tag = settings.image_ref(deploy_tag)
    project_root = str(settings.project_root)

    if _buildx_available():
        build_cmd = [
            "docker", "buildx", "build",
            "--platform", "linux/amd64",
            "-t", full_tag,
            ".",
        ]
        if push:
            build_cmd.append("--push")
        build = run_command(build_cmd, cwd=project_root, timeout=1800)
    else:
        build = run_command(
            ["docker", "build", "-t", full_tag, "."],
            cwd=project_root,
            timeout=1800,
        )

    if build["returncode"] != 0:
        return error(
            "build_docker_image",
            "Docker build failed",
            image_tag=full_tag,
            output=build,
        )

    return success(
        "build_docker_image",
        f"Built Docker image: {full_tag}",
        image_tag=full_tag,
        pushed_with_buildx=push and _buildx_available(),
        output=build,
    )
