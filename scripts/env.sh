# Carregue com: source scripts/env.sh
# Ajuste conta/perfil/região aqui antes de qualquer deploy.
# Configuração local (fora do git): .labs.env na raiz deste repositório ou, para todos os labs,
# ~/.config/aws-labs/labs.env. Modelo em .labs.env.example (ex.: AWS_PROFILE=meu-perfil).
_REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
for _LABS_ENV in "$_REPO_ROOT/.labs.env" "${XDG_CONFIG_HOME:-$HOME/.config}/aws-labs/labs.env"; do
  if [ -f "$_LABS_ENV" ]; then set -a; source "$_LABS_ENV"; set +a; break; fi
done
export AWS_PROFILE="${AWS_PROFILE:-default}"
export AWS_REGION="${AWS_REGION:-us-east-1}"   # precisa ter AgentCore Browser + Runtime
export LAB_ID="01-agentcore-browser-crawler"
export PREFIX="${PREFIX:-lab01crawler}"
export BASE_STACK="${PREFIX}-base"
export AGENT_STACK="${PREFIX}-agent"
export RUNTIME_STACK="${PREFIX}-runtime"      # servidor MCP (fase 4)
# Modelo padrão: Amazon Nova 2 Lite (sem assinatura do Marketplace). Alternativa com raciocínio melhor:
#   MODEL_ID=us.anthropic.claude-haiku-4-5-20251001-v1:0 MODEL_PRICE_IN=1.00 MODEL_PRICE_OUT=5.00
export MODEL_ID="${MODEL_ID:-us.amazon.nova-2-lite-v1:0}"
export MODEL_PRICE_IN="${MODEL_PRICE_IN:-0.33}"    # US$ por 1M tokens de entrada (us-east-1, on-demand)
export MODEL_PRICE_OUT="${MODEL_PRICE_OUT:-2.75}"  # US$ por 1M tokens de saída

out() {  # out <stack> <OutputKey>
  aws cloudformation describe-stacks --stack-name "$1" --region "$AWS_REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$2'].OutputValue" --output text 2>/dev/null
}
