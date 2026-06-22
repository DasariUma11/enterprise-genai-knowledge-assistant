"""Full deployment pipeline orchestration."""

import json

from deploy.mcp_server.tools.deployment_helpers import error, success
from deploy.mcp_server.tools.docker_hub_publisher import push_image_to_docker_hub
from deploy.mcp_server.tools.docker_image_builder import build_docker_image
from deploy.mcp_server.tools.gke_kubernetes_deployer import deploy_to_gke, expose_via_load_balancer


def _parse_result(result_json: str) -> dict:
    return json.loads(result_json)


def deploy_full_pipeline(tag: str | None = None) -> str:
    """Run the full deployment pipeline: build, push, deploy, expose."""
    steps: list[dict] = []

    build_result = _parse_result(build_docker_image(tag=tag))
    steps.append({"step": "build_docker_image", "result": build_result})
    if build_result.get("status") != "success":
        return error(
            "deploy_full_pipeline",
            "Pipeline failed at build_docker_image",
            steps=steps,
        )

    image_tag = build_result["image_tag"]

    if build_result.get("pushed_with_buildx"):
        steps.append({
            "step": "push_image_to_docker_hub",
            "result": {"status": "success", "message": "Skipped — image pushed during buildx build"},
        })
    else:
        push_result = _parse_result(push_image_to_docker_hub(image_tag))
        steps.append({"step": "push_image_to_docker_hub", "result": push_result})
        if push_result.get("status") != "success":
            return error(
                "deploy_full_pipeline",
                "Pipeline failed at push_image_to_docker_hub",
                image_tag=image_tag,
                steps=steps,
            )

    deploy_result = _parse_result(deploy_to_gke(image_tag))
    steps.append({"step": "deploy_to_gke", "result": deploy_result})
    if deploy_result.get("status") != "success":
        return error(
            "deploy_full_pipeline",
            "Pipeline failed at deploy_to_gke",
            image_tag=image_tag,
            steps=steps,
        )

    expose_result = _parse_result(expose_via_load_balancer())
    steps.append({"step": "expose_via_load_balancer", "result": expose_result})
    if expose_result.get("status") != "success":
        return error(
            "deploy_full_pipeline",
            "Pipeline failed at expose_via_load_balancer",
            image_tag=image_tag,
            steps=steps,
        )

    return success(
        "deploy_full_pipeline",
        f"Full deployment pipeline completed. App URL: {expose_result.get('url')}",
        image_tag=image_tag,
        url=expose_result.get("url"),
        external_ip=expose_result.get("external_ip"),
        static_ip_hint=expose_result.get("static_ip_hint"),
        steps=steps,
    )
