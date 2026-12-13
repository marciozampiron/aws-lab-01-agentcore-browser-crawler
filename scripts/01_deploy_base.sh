#!/usr/bin/env bash
# Cria bucket, browser customizado, Cognito, ECR e roles. Custo parado: ~zero.
set -euo pipefail
cd "$(dirname "$0")/.." && source scripts/env.sh
echo "Conta: $(aws sts get-caller-identity --query Account --output text)  Região: $AWS_REGION"
aws cloudformation deploy --region "$AWS_REGION" \
  --stack-name "$BASE_STACK" --template-file infra/base.yaml \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides Prefix="$PREFIX" EnableRecording="${ENABLE_RECORDING:-true}" \
  --tags project=aws-labs lab="$LAB_ID"
aws cloudformation describe-stacks --stack-name "$BASE_STACK" --region "$AWS_REGION" \
  --query "Stacks[0].Outputs" --output table
echo
echo "Para usar o browser customizado (com gravação) no crawler local:"
echo "  export BROWSER_ID=$(out "$BASE_STACK" BrowserId) OUTPUT_BUCKET=$(out "$BASE_STACK" BucketName)"
