#!/usr/bin/env bash
# Remove TUDO do lab: sessões abertas, Runtimes (agente e MCP), bucket (com conteúdo), ECR, Cognito, roles, browser.
set -euo pipefail
cd "$(dirname "$0")/.." && source scripts/env.sh
BROWSER_ID=$(out "$BASE_STACK" BrowserId || true)
BUCKET=$(out "$BASE_STACK" BucketName || true)

if [ -n "$BROWSER_ID" ] && [ "$BROWSER_ID" != "None" ]; then
  echo "Encerrando sessões abertas do browser $BROWSER_ID..."
  for S in $(aws bedrock-agentcore list-browser-sessions --browser-identifier "$BROWSER_ID" \
             --status READY --region "$AWS_REGION" --query "items[].sessionId" --output text 2>/dev/null); do
    aws bedrock-agentcore stop-browser-session --browser-identifier "$BROWSER_ID" --session-id "$S" --region "$AWS_REGION" || true
  done
fi

for STK in "$AGENT_STACK" "$RUNTIME_STACK"; do
  echo "Apagando stack $STK (se existir)..."
  aws cloudformation delete-stack --stack-name "$STK" --region "$AWS_REGION"
  aws cloudformation wait stack-delete-complete --stack-name "$STK" --region "$AWS_REGION"
done

if [ -n "$BUCKET" ] && [ "$BUCKET" != "None" ]; then
  echo "Esvaziando s3://$BUCKET..."
  aws s3 rm "s3://$BUCKET" --recursive --region "$AWS_REGION" || true
fi

echo "Apagando stack $BASE_STACK (ECR é esvaziado automaticamente)..."
aws cloudformation delete-stack --stack-name "$BASE_STACK" --region "$AWS_REGION"
aws cloudformation wait stack-delete-complete --stack-name "$BASE_STACK" --region "$AWS_REGION"

echo "Pronto. Confira se sobrou algo com a tag lab=$LAB_ID:"
aws resourcegroupstaggingapi get-resources --tag-filters Key=lab,Values="$LAB_ID" \
  --region "$AWS_REGION" --query "ResourceTagMappingList[].ResourceARN" --output text
echo "Apagando log groups dos Runtimes do lab (/aws/bedrock-agentcore/runtimes/${PREFIX}_*)..."
for G in $(aws logs describe-log-groups --log-group-name-prefix "/aws/bedrock-agentcore/runtimes/${PREFIX}_" \
           --region "$AWS_REGION" --query "logGroups[].logGroupName" --output text); do
  aws logs delete-log-group --log-group-name "$G" --region "$AWS_REGION" && echo "  apagado: $G"
done
./scripts/clean_local.sh
