#!/usr/bin/env bash
# Builda uma imagem ARM64 e envia ao ECR.
# Uso: ./scripts/02_build_push.sh agent   (agente Strands, fase 3)
#      ./scripts/02_build_push.sh mcp     (servidor MCP, fase 4)
# Em máquina x86, habilite emulação ARM uma vez:
#   docker run --privileged --rm tonistiigi/binfmt --install arm64
# Se o pip do build falhar com "Temporary failure in name resolution" (DNS do bridge do Docker),
# rode com BUILD_NETWORK=host ./scripts/02_build_push.sh agent
set -euo pipefail
cd "$(dirname "$0")/.." && source scripts/env.sh
KIND="${1:-agent}"
case "$KIND" in
  agent) DOCKERFILE=agent/Dockerfile ;;
  mcp)   DOCKERFILE=mcp_server/Dockerfile ;;
  *) echo "Uso: $0 agent|mcp"; exit 1 ;;
esac
REPO_URI=$(out "$BASE_STACK" RepositoryUri)
[ -n "$REPO_URI" ] && [ "$REPO_URI" != "None" ] || { echo "Rode 01_deploy_base.sh antes"; exit 1; }
TAG="$KIND-$(date +%Y%m%d%H%M%S)"
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "${REPO_URI%%/*}"
docker buildx build --platform linux/arm64 ${BUILD_NETWORK:+--network "$BUILD_NETWORK"} -f "$DOCKERFILE" -t "$REPO_URI:$TAG" --push .
echo "$REPO_URI:$TAG" > ".last_image_$KIND"
echo "Imagem: $REPO_URI:$TAG"
