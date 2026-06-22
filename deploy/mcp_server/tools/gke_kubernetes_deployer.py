"""Kubernetes deployment tools for the deployment MCP agent."""

import subprocess
import time
from pathlib import Path

from deploy.mcp_server.deployment_settings import settings
from deploy.mcp_server.tools.deployment_helpers import error, run_command, success
from deploy.mcp_server.tools.docker_hub_publisher import get_cluster_credentials

RENDERED_DIR_NAME = ".rendered"


def _rendered_dir() -> Path:
    rendered = settings.project_root / "deploy" / RENDERED_DIR_NAME
    rendered.mkdir(parents=True, exist_ok=True)
    return rendered


def _render_deployment_manifest(image_tag: str) -> Path:
    source = settings.k8s_dir / "deployment.yaml"
    rendered = _rendered_dir() / "deployment.yaml"
    content = source.read_text(encoding="utf-8").replace("IMAGE_PLACEHOLDER", image_tag)
    rendered.write_text(content, encoding="utf-8")
    return rendered


def _render_service_manifest() -> Path:
    source = settings.k8s_dir / "service.yaml"
    rendered = _rendered_dir() / "service.yaml"
    content = source.read_text(encoding="utf-8")
    if settings.static_ip:
        insert = f"  loadBalancerIP: {settings.static_ip}\n"
        content = content.replace("  selector:\n", f"{insert}  selector:\n")
    rendered.write_text(content, encoding="utf-8")
    return rendered


def _render_ingress_manifest() -> Path | None:
    if not settings.ingress_host:
        return None

    source = settings.k8s_dir / "ingress.yaml"
    content = source.read_text(encoding="utf-8")
    content = content.replace("INGRESS_HOST_PLACEHOLDER", settings.ingress_host)
    content = content.replace("INGRESS_CLASS_PLACEHOLDER", settings.ingress_class)

    if settings.ingress_static_ip:
        content = content.replace(
            "# Optional: kubernetes.io/ingress.global-static-ip-name: INGRESS_STATIC_IP_PLACEHOLDER",
            f"kubernetes.io/ingress.global-static-ip-name: {settings.ingress_static_ip}",
        )
    else:
        content = content.replace(
            "    # Optional: kubernetes.io/ingress.global-static-ip-name: INGRESS_STATIC_IP_PLACEHOLDER\n",
            "",
        )

    rendered = _rendered_dir() / "ingress.yaml"
    rendered.write_text(content, encoding="utf-8")
    return rendered


def create_or_update_secret() -> dict:
    if not settings.google_api_key:
        return {
            "returncode": 1,
            "stdout": "",
            "stderr": "GOOGLE_API_KEY is not set",
            "command": "create secret",
        }

    return run_command(
        [
            "kubectl", "create", "secret", "generic", "genai-assistant-secrets",
            f"--namespace={settings.k8s_namespace}",
            f"--from-literal=google-api-key={settings.google_api_key}",
            "--dry-run=client", "-o", "yaml",
        ],
        timeout=60,
    )


def apply_secret() -> dict:
    create = create_or_update_secret()
    if create["returncode"] != 0:
        return create

    result = subprocess.run(
        ["kubectl", "apply", "-f", "-"],
        input=create["stdout"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return {
        "command": "kubectl apply secret",
        "returncode": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }


def _get_external_address() -> str:
    service_name = "genai-assistant-ui"
    ip_result = run_command(
        [
            "kubectl", "get", "svc", service_name,
            f"--namespace={settings.k8s_namespace}",
            "-o", "jsonpath={.status.loadBalancer.ingress[0].ip}",
        ],
        timeout=30,
    )
    address = ip_result["stdout"].strip()
    if address and address != "<none>":
        return address

    hostname_result = run_command(
        [
            "kubectl", "get", "svc", service_name,
            f"--namespace={settings.k8s_namespace}",
            "-o", "jsonpath={.status.loadBalancer.ingress[0].hostname}",
        ],
        timeout=30,
    )
    return hostname_result["stdout"].strip()


def deploy_to_gke(image_tag: str) -> str:
    """Deploy the application to GKE using rendered Kubernetes manifests."""
    missing = settings.validate_required()
    if missing:
        return error(
            "deploy_to_gke",
            f"Missing required configuration: {', '.join(missing)}",
        )

    if not image_tag:
        return error("deploy_to_gke", "image_tag is required")

    creds = get_cluster_credentials()
    if creds["returncode"] != 0:
        return error(
            "deploy_to_gke",
            "Failed to get GKE cluster credentials",
            image_tag=image_tag,
            output=creds,
        )

    namespace_apply = run_command(
        ["kubectl", "apply", "-f", str(settings.k8s_dir / "namespace.yaml")],
        timeout=60,
    )
    if namespace_apply["returncode"] != 0:
        return error(
            "deploy_to_gke",
            "Failed to apply namespace manifest",
            image_tag=image_tag,
            output=namespace_apply,
        )

    secret_result = apply_secret()
    if secret_result["returncode"] != 0:
        return error(
            "deploy_to_gke",
            "Failed to create or update Kubernetes secret",
            image_tag=image_tag,
            output=secret_result,
        )

    pvc_apply = run_command(
        ["kubectl", "apply", "-f", str(settings.k8s_dir / "pvc.yaml")],
        timeout=60,
    )
    if pvc_apply["returncode"] != 0:
        return error(
            "deploy_to_gke",
            "Failed to apply PVC manifest",
            image_tag=image_tag,
            output=pvc_apply,
        )

    rendered_deployment = _render_deployment_manifest(image_tag)
    deployment_apply = run_command(
        ["kubectl", "apply", "-f", str(rendered_deployment)],
        timeout=120,
    )
    if deployment_apply["returncode"] != 0:
        return error(
            "deploy_to_gke",
            "Failed to apply deployment manifest",
            image_tag=image_tag,
            output=deployment_apply,
        )

    rendered_service = _render_service_manifest()
    service_apply = run_command(
        ["kubectl", "apply", "-f", str(rendered_service)],
        timeout=60,
    )
    if service_apply["returncode"] != 0:
        return error(
            "deploy_to_gke",
            "Failed to apply service manifest",
            image_tag=image_tag,
            output=service_apply,
        )

    ingress_apply = None
    rendered_ingress = _render_ingress_manifest()
    if rendered_ingress is not None:
        ingress_apply = run_command(
            ["kubectl", "apply", "-f", str(rendered_ingress)],
            timeout=60,
        )
        if ingress_apply["returncode"] != 0:
            return error(
                "deploy_to_gke",
                "Failed to apply ingress manifest",
                image_tag=image_tag,
                output=ingress_apply,
            )

    rollout = run_command(
        [
            "kubectl", "rollout", "status",
            "deployment/genai-assistant",
            f"--namespace={settings.k8s_namespace}",
            "--timeout=300s",
        ],
        timeout=320,
    )
    if rollout["returncode"] != 0:
        return error(
            "deploy_to_gke",
            "Deployment rollout did not complete successfully",
            image_tag=image_tag,
            output=rollout,
        )

    return success(
        "deploy_to_gke",
        f"Deployed {image_tag} to GKE namespace {settings.k8s_namespace}",
        image_tag=image_tag,
        namespace=settings.k8s_namespace,
        output={
            "credentials": creds,
            "namespace": namespace_apply,
            "secret": secret_result,
            "pvc": pvc_apply,
            "deployment": deployment_apply,
            "service": service_apply,
            "ingress": ingress_apply,
            "rollout": rollout,
        },
    )


def expose_via_load_balancer(timeout_seconds: int = 300) -> str:
    """Wait for the LoadBalancer external IP and return the public URL."""
    missing = settings.validate_required()
    if missing:
        return error(
            "expose_via_load_balancer",
            f"Missing required configuration: {', '.join(missing)}",
        )

    service_name = "genai-assistant-ui"

    if settings.static_ip:
        url = f"http://{settings.static_ip}"
        return success(
            "expose_via_load_balancer",
            f"Application exposed at {url} (STATIC_IP)",
            external_ip=settings.static_ip,
            url=url,
            service=service_name,
            namespace=settings.k8s_namespace,
        )

    deadline = time.time() + timeout_seconds
    last_address = ""

    while time.time() < deadline:
        last_address = _get_external_address()
        if last_address and last_address not in ("<pending>", "<none>"):
            url = f"http://{last_address}"
            extra: dict = {
                "external_ip": last_address,
                "url": url,
                "service": service_name,
                "namespace": settings.k8s_namespace,
            }
            if settings.ingress_host:
                extra["ingress_host"] = settings.ingress_host
                extra["ingress_url"] = f"http://{settings.ingress_host}"
            if not settings.static_ip:
                extra["static_ip_hint"] = (
                    "To reserve a static IP: gcloud compute addresses create "
                    "genai-static-ip --region <REGION>, then set STATIC_IP and redeploy."
                )
            return success(
                "expose_via_load_balancer",
                f"Application exposed at {url}",
                **extra,
            )
        time.sleep(5)

    return error(
        "expose_via_load_balancer",
        f"Timed out waiting for LoadBalancer external IP after {timeout_seconds}s",
        service=service_name,
        namespace=settings.k8s_namespace,
        last_address=last_address,
    )
