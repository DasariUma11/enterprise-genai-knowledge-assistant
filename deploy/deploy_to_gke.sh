#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
K8S_DIR="${SCRIPT_DIR}/k8s"
RENDERED_DIR="${SCRIPT_DIR}/.rendered"

if [[ $# -gt 0 && ("$1" == "-h" || "$1" == "--help") ]]; then
  cat <<'EOF'
Usage: ./deploy/deploy_to_gke.sh

Required environment variables:
  DOCKER_HUB_USERNAME   Docker Hub username
  IMAGE_NAME            Docker image name
  IMAGE_TAG             Docker image tag (e.g. latest)
  GCP_PROJECT           Google Cloud project ID
  GKE_CLUSTER           GKE cluster name
  GKE_ZONE              GKE cluster zone or region
  GOOGLE_API_KEY        API key used by the app (for K8s secret)

Optional:
  NAMESPACE             Kubernetes namespace (default: genai-assistant)
  GCP_REGION            GCP region (default: us-central1)
  DOCKER_PASSWORD       Docker Hub password if not already logged in
  UNIQUE_TAG            Set to true to append timestamp to IMAGE_TAG
  STATIC_IP             Reserved GCP static IP for the LoadBalancer Service
  INGRESS_HOST          Hostname for GKE Ingress (e.g. genai.example.com)
  INGRESS_STATIC_IP     Reserved GCP static IP name for the Ingress
  INGRESS_CLASS         Ingress class (default: gce)
EOF
  exit 0
fi

# Load deploy/.env only (project .env may contain unquoted values with spaces)
if [[ -f "${SCRIPT_DIR}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${SCRIPT_DIR}/.env"
  set +a
fi

: "${DOCKER_HUB_USERNAME:?Need DOCKER_HUB_USERNAME set}"
: "${IMAGE_NAME:?Need IMAGE_NAME set}"
: "${IMAGE_TAG:?Need IMAGE_TAG set}"
: "${GCP_PROJECT:?Need GCP_PROJECT set}"
: "${GKE_CLUSTER:?Need GKE_CLUSTER set}"
: "${GKE_ZONE:?Need GKE_ZONE set}"
: "${GOOGLE_API_KEY:?Need GOOGLE_API_KEY set}"

NAMESPACE="${NAMESPACE:-genai-assistant}"
UNIQUE_TAG="${UNIQUE_TAG:-false}"
STATIC_IP="${STATIC_IP:-}"
INGRESS_HOST="${INGRESS_HOST:-}"
INGRESS_STATIC_IP="${INGRESS_STATIC_IP:-}"
INGRESS_CLASS="${INGRESS_CLASS:-gce}"

if [[ "${UNIQUE_TAG}" == "true" ]]; then
  DEPLOY_TAG="${IMAGE_TAG}-$(date +%s)"
  echo "Using unique image tag: ${DEPLOY_TAG}"
else
  DEPLOY_TAG="${IMAGE_TAG}"
fi
IMAGE_REF="${DOCKER_HUB_USERNAME}/${IMAGE_NAME}:${DEPLOY_TAG}"

echo "Logging in to Docker Hub..."
if [[ -n "${DOCKER_PASSWORD:-}" ]]; then
  echo "${DOCKER_PASSWORD}" | docker login --username "${DOCKER_HUB_USERNAME}" --password-stdin
else
  docker login
fi

echo "Building Docker image ${IMAGE_REF}..."
BUILT_WITH_BUILDX=false
cd "${PROJECT_ROOT}"
if docker buildx version >/dev/null 2>&1; then
  if ! docker buildx inspect default >/dev/null 2>&1; then
    docker buildx create --use >/dev/null 2>&1 || true
  fi
  docker buildx build --platform linux/amd64 -t "${IMAGE_REF}" --push .
  BUILT_WITH_BUILDX=true
else
  docker build -t "${IMAGE_REF}" .
fi

if [[ "${BUILT_WITH_BUILDX}" != "true" ]]; then
  echo "Pushing ${IMAGE_REF} to Docker Hub..."
  docker push "${IMAGE_REF}"
fi

echo "Configuring gcloud and kubectl..."
gcloud config set project "${GCP_PROJECT}"
gcloud auth configure-docker --quiet

if command -v gke-gcloud-auth-plugin >/dev/null 2>&1; then
  gcloud config set container/use_gke_gcloud_auth_plugin true || true
else
  echo "Warning: gke-gcloud-auth-plugin not found. Install it if kubectl auth fails."
fi

gcloud container clusters get-credentials "${GKE_CLUSTER}" --location "${GKE_ZONE}" --project "${GCP_PROJECT}"

mkdir -p "${RENDERED_DIR}"

echo "Rendering Kubernetes manifests..."
sed "s|IMAGE_PLACEHOLDER|${IMAGE_REF}|g" "${K8S_DIR}/deployment.yaml" > "${RENDERED_DIR}/deployment.yaml"

SERVICE_CONTENT="$(cat "${K8S_DIR}/service.yaml")"
if [[ -n "${STATIC_IP}" ]]; then
  awk -v ip="${STATIC_IP}" '/^  selector:/ { print "  loadBalancerIP: " ip } { print }' "${K8S_DIR}/service.yaml" > "${RENDERED_DIR}/service.yaml"
else
  cp "${K8S_DIR}/service.yaml" "${RENDERED_DIR}/service.yaml"
fi

kubectl apply -f "${K8S_DIR}/namespace.yaml"
kubectl create secret generic genai-assistant-secrets \
  --namespace="${NAMESPACE}" \
  --from-literal=google-api-key="${GOOGLE_API_KEY}" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "${K8S_DIR}/pvc.yaml"
kubectl apply -f "${RENDERED_DIR}/deployment.yaml"
kubectl apply -f "${RENDERED_DIR}/service.yaml"

if [[ -n "${INGRESS_HOST}" ]]; then
  INGRESS_FILE="${RENDERED_DIR}/ingress.yaml"
  sed \
    -e "s|INGRESS_HOST_PLACEHOLDER|${INGRESS_HOST}|g" \
    -e "s|INGRESS_CLASS_PLACEHOLDER|${INGRESS_CLASS}|g" \
    "${K8S_DIR}/ingress.yaml" > "${INGRESS_FILE}"
  if [[ -n "${INGRESS_STATIC_IP}" ]]; then
  sed -i.bak "s|# Optional: kubernetes.io/ingress.global-static-ip-name: INGRESS_STATIC_IP_PLACEHOLDER|kubernetes.io/ingress.global-static-ip-name: ${INGRESS_STATIC_IP}|" "${INGRESS_FILE}"
  rm -f "${INGRESS_FILE}.bak"
  fi
  kubectl apply -f "${INGRESS_FILE}"
fi

echo "Waiting for deployment rollout..."
kubectl rollout status deployment/genai-assistant --namespace="${NAMESPACE}" --timeout=300s

echo "Deployment complete."
kubectl get deployments -n "${NAMESPACE}"
kubectl get svc -n "${NAMESPACE}"

if [[ -n "${STATIC_IP}" ]]; then
  EXTERNAL_IP="${STATIC_IP}"
  echo "Using provided STATIC_IP: ${EXTERNAL_IP}"
else
  echo "Waiting for external IP to be assigned to genai-assistant-ui..."
  EXTERNAL_IP=""
  for _ in $(seq 1 60); do
    EXTERNAL_IP=$(kubectl get svc genai-assistant-ui -n "${NAMESPACE}" -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || true)
    if [[ -z "${EXTERNAL_IP}" ]]; then
      EXTERNAL_IP=$(kubectl get svc genai-assistant-ui -n "${NAMESPACE}" -o jsonpath='{.status.loadBalancer.ingress[0].hostname}' 2>/dev/null || true)
    fi
    if [[ -n "${EXTERNAL_IP}" && "${EXTERNAL_IP}" != "<none>" ]]; then
      break
    fi
    sleep 5
  done
fi

if [[ -z "${EXTERNAL_IP}" ]]; then
  echo "ERROR: External IP not assigned within timeout. Check Service status:"
  kubectl get svc genai-assistant-ui -n "${NAMESPACE}"
  exit 1
fi

echo "Application is available at: http://${EXTERNAL_IP}/"
echo "Verify with: curl http://${EXTERNAL_IP}/"
if [[ -n "${INGRESS_HOST}" ]]; then
  echo "Ingress configured for host: http://${INGRESS_HOST}"
  echo "Check Ingress: kubectl get ingress genai-assistant-ingress -n ${NAMESPACE}"
fi

if [[ -z "${STATIC_IP}" ]]; then
  echo "To reserve a static IP for production:"
  echo "  gcloud compute addresses create genai-static-ip --region <REGION>"
  echo "Then set STATIC_IP in deploy/.env and rerun this script."
fi
