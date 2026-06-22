"""Deployment MCP server configuration."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class GKEDeploymentSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="deploy/.env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    # Docker Hub
    docker_hub_username: str = ""
    image_name: str = "enterprise-genai-knowledge-assistant"
    image_tag: str = "latest"
    unique_tag: bool = False
    docker_password: str = ""

    # GCP / GKE
    gcp_project_id: str = Field(default="", validation_alias="GCP_PROJECT")
    gcp_region: str = "us-central1"
    gke_cluster_name: str = Field(default="", validation_alias="GKE_CLUSTER")
    gke_location: str = Field(default="", validation_alias="GKE_ZONE")
    k8s_namespace: str = Field(default="genai-assistant", validation_alias="NAMESPACE")
    google_api_key: str = ""

    # Optional external access
    static_ip: str = ""
    ingress_host: str = ""
    ingress_static_ip: str = ""
    ingress_class: str = "gce"

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[2]

    @property
    def k8s_dir(self) -> Path:
        return self.project_root / "deploy" / "k8s"

    def image_ref(self, tag: str) -> str:
        return f"{self.docker_hub_username}/{self.image_name}:{tag}"

    def resolve_deploy_tag(self, tag: str | None = None) -> str:
        base = tag or self.image_tag
        if self.unique_tag:
            from deploy.mcp_server.tools.deployment_helpers import utc_timestamp_tag
            return f"{base}-{utc_timestamp_tag()}"
        return base

    def validate_required(self) -> list[str]:
        missing = []
        if not self.docker_hub_username:
            missing.append("DOCKER_HUB_USERNAME")
        if not self.gcp_project_id:
            missing.append("GCP_PROJECT")
        if not self.gke_cluster_name:
            missing.append("GKE_CLUSTER")
        if not self.gke_location:
            missing.append("GKE_ZONE")
        return missing


settings = GKEDeploymentSettings()
