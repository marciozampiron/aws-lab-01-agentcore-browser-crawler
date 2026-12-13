# Use com: source scripts/get_token.sh
# Cria (uma vez) o usuário no Cognito e exporta BEARER_TOKEN (vale 60 min) e AGENT_ARN.
cd "$(dirname "${BASH_SOURCE[0]}")/.." && source scripts/env.sh
POOL_ID=$(out "$BASE_STACK" UserPoolId)
CLIENT_ID=$(out "$BASE_STACK" UserPoolClientId)
: "${COGNITO_USERNAME:=labuser}"
if [ -z "${COGNITO_PASSWORD:-}" ]; then read -rsp "Senha do usuário $COGNITO_USERNAME (min 12): " COGNITO_PASSWORD; echo; fi
if ! aws cognito-idp admin-get-user --user-pool-id "$POOL_ID" --username "$COGNITO_USERNAME" --region "$AWS_REGION" >/dev/null 2>&1; then
  aws cognito-idp admin-create-user --user-pool-id "$POOL_ID" --username "$COGNITO_USERNAME" \
    --message-action SUPPRESS --region "$AWS_REGION" >/dev/null
  aws cognito-idp admin-set-user-password --user-pool-id "$POOL_ID" --username "$COGNITO_USERNAME" \
    --password "$COGNITO_PASSWORD" --permanent --region "$AWS_REGION"
fi
export BEARER_TOKEN=$(aws cognito-idp initiate-auth --client-id "$CLIENT_ID" --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters "USERNAME=$COGNITO_USERNAME,PASSWORD=$COGNITO_PASSWORD" --region "$AWS_REGION" \
  --query AuthenticationResult.AccessToken --output text)
export AGENT_ARN=$(out "$RUNTIME_STACK" AgentRuntimeArn)
echo "BEARER_TOKEN e AGENT_ARN exportados."
cd - >/dev/null
