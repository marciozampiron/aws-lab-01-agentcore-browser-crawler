#!/usr/bin/env bash
# Publica o agente Strands no AgentCore Runtime (cobra só enquanto processa).
set -euo pipefail
cd "$(dirname "$0")/.." && source scripts/env.sh
IMAGE="${IMAGE:-$(cat .last_image_agent)}"
aws cloudformation deploy --region "$AWS_REGION" \
  --stack-name "$AGENT_STACK" --template-file infra/agent.yaml \
  --parameter-overrides Prefix="$PREFIX" ImageUri="$IMAGE" ModelId="$MODEL_ID" \
    ModelPriceIn="$MODEL_PRICE_IN" ModelPriceOut="$MODEL_PRICE_OUT" \
    RuntimeRoleArn="$(out "$BASE_STACK" RuntimeRoleArn)" \
    BrowserId="$(out "$BASE_STACK" BrowserId)" \
    BucketName="$(out "$BASE_STACK" BucketName)" \
  --tags project=aws-labs lab="$LAB_ID"
echo "AGENT_RUNTIME_ARN=$(out "$AGENT_STACK" AgentRuntimeArn)"
echo "Teste: python client/invoke_agent.py \"Leia https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html e resuma em 5 tópicos\""
