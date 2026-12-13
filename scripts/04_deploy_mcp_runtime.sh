#!/usr/bin/env bash
# Fase 4: publica o servidor MCP no AgentCore Runtime (cobra só enquanto processa requisições).
set -euo pipefail
cd "$(dirname "$0")/.." && source scripts/env.sh
IMAGE="${IMAGE:-$(cat .last_image_mcp)}"
aws cloudformation deploy --region "$AWS_REGION" \
  --stack-name "$RUNTIME_STACK" --template-file infra/runtime.yaml \
  --parameter-overrides Prefix="$PREFIX" ImageUri="$IMAGE" \
    RuntimeRoleArn="$(out "$BASE_STACK" RuntimeRoleArn)" \
    DiscoveryUrl="$(out "$BASE_STACK" DiscoveryUrl)" \
    ClientId="$(out "$BASE_STACK" UserPoolClientId)" \
    BrowserId="$(out "$BASE_STACK" BrowserId)" \
    BucketName="$(out "$BASE_STACK" BucketName)" \
  --tags project=aws-labs lab="$LAB_ID"
ARN=$(out "$RUNTIME_STACK" AgentRuntimeArn)
ENC=$(python3 -c "import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe=''))" "$ARN")
echo "AGENT_ARN=$ARN"
echo "MCP URL: https://bedrock-agentcore.$AWS_REGION.amazonaws.com/runtimes/$ENC/invocations?qualifier=DEFAULT"
