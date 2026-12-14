# Passo a passo: Agente Strands com AgentCore Browser no AgentCore Runtime

Todos os comandos rodam a partir da raiz do repositório com o venv ativo e
`source scripts/env.sh`.

> O navegador **sempre** roda na AWS (AgentCore Browser), em todas as fases. O que muda é onde roda o
> código que o controla: na sua máquina (fases 1 e 2) ou no AgentCore Runtime (fases 3 e 4).

## Fase 0 — Preparação

- [ ] Brief lido (README)
- [ ] Conferir a [estimativa inicial de US$ 0,25 e o orçamento de US$ 0,50](cost.md) antes de executar o lab.
- [ ] `aws sts get-caller-identity` mostra a conta de testes
- [ ] Região com AgentCore Browser e Runtime (`us-east-1` ou `us-west-2`)
- [ ] Modelo padrão `us.amazon.nova-2-lite-v1:0` no Bedrock (modelo da Amazon: não precisa de assinatura no Marketplace).
      Opcional: `MODEL_ID=us.anthropic.claude-haiku-4-5-20251001-v1:0 MODEL_PRICE_IN=1.00 MODEL_PRICE_OUT=5.00`. Modelos da
      Anthropic exigem assinatura no AWS Marketplace com forma de pagamento válida na conta pagadora; sem isso dá
      `INVALID_PAYMENT_INSTRUMENT`.
- [ ] Docker com `buildx` (fases 3 e 4)
- [ ] Permissões: CloudFormation, IAM, S3, ECR, Cognito, `bedrock-agentcore:*`, `bedrock:InvokeModel*`

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
source scripts/env.sh
```

## Fase 1 — Crawler pelo terminal

**Objetivo:** provar a navegação remota sem criar nenhum recurso. Usa o `aws.browser.v1`, que já existe na conta.

```bash
python -m crawler.cli https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html --max-pages 3 --max-depth 1
# resultado em output/crawls/<host>/<timestamp>.jsonl
```

Durante o crawl, abra **Console > Bedrock AgentCore > Built-in tools > Browser** para ver a sessão ao vivo (Live View).

**O que observar:** sessão isolada e efêmera; conexão CDP via WebSocket assinado (SigV4);
`client.stop()` encerrando a cobrança; timeout padrão de 15 min (máx. 8 h); tempo por página (`elapsed_ms`).

**Crawl de 10 páginas (critério 1).** O blog tem poucas páginas públicas rastreáveis (o `robots.txt` do Blogger bloqueia
`/search`), então o teste de 10 páginas de 2026-12-14 usou o site de treino [Books to Scrape](https://books.toscrape.com/):

```bash
unset OUTPUT_BUCKET   # JSONL em output/ em vez do S3
python -m crawler.cli https://books.toscrape.com/index.html --region us-east-1 --browser-id aws.browser.v1 \
  --max-pages 10 --max-depth 2 --delay 1
```

Confira no JSONL que as 10 linhas têm URL, título e texto distintos, status 200 e `error: null`: o crawler conta bloqueios
por `robots.txt` e erros no limite de páginas. Resultado em [results.md](results.md#teste-complementar-da-fase-1-10-páginas-2026-12-14).

## Fase 2 — Agente Strands local

**Objetivo:** testar o agente com o mesmo código que vai para o Runtime, antes de pagar por deploy.

```bash
# modo direto (CLI)
python -m agent.crawler_agent "Leia https://aws.amazon.com/bedrock/agentcore/ e explique em 5 tópicos o que é o AgentCore"

# modo servidor, igual ao contrato do Runtime (POST /invocations, GET /ping na porta 8080)
python -m agent.app &
curl -s localhost:8080/ping
curl -s localhost:8080/invocations -H 'Content-Type: application/json' \
     -d '{"prompt": "Qual o timeout máximo de uma sessão do AgentCore Browser? Confirme na documentação."}'
kill %1
```

**O que observar:** quais ferramentas o agente chama e em que ordem (`crawl_site`, `fetch_page`, `aws_kb_*`);
tokens e custo no campo `usage`.

## Fase 3 — Agente Strands no AgentCore Runtime

**Objetivo:** tudo rodando na AWS. O agente e o crawler ficam num container no AgentCore Runtime; você só chama a API.

```bash
./scripts/01_deploy_base.sh        # S3, browser com gravação, Cognito, ECR, role de execução (~2 min)

docker run --privileged --rm tonistiigi/binfmt --install arm64   # só em máquina x86, uma vez
./scripts/02_build_push.sh agent   # imagem ARM64 do agente -> ECR
# se o pip do build falhar com "Temporary failure in name resolution": BUILD_NETWORK=host ./scripts/02_build_push.sh agent
./scripts/03_deploy_agent.sh       # Runtime do agente (HTTP, IAM); imprime AGENT_RUNTIME_ARN

python client/invoke_agent.py "Faça crawl de https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html com até 3 páginas e liste os títulos encontrados"
python client/invoke_agent.py "Leia https://aws.amazon.com/bedrock/agentcore/pricing/ e explique como o Browser é cobrado"
```

Replays das sessões: **Console > AgentCore > Browser > lab01crawler_browser > Sessions > View recording**
(prints de referência em [results.md](results.md#prints-do-console-fase-3)).
Logs: CloudWatch, grupo `/aws/bedrock-agentcore/runtimes/lab01crawler_agent-*`.

**O que observar:** cold start da primeira chamada vs. as seguintes; tempo total vs. fase 2;
JSONL em `s3://<bucket>/crawls/`; replay da sessão; tokens e custo no `usage`.

## Fase 4 — Servidor MCP no AgentCore Runtime

**Objetivo:** expor o mesmo crawler para qualquer cliente MCP (Claude Code, Kiro, MCP Inspector).

```bash
# teste local primeiro (opcional)
python mcp_server/server.py &          # HTTP em http://localhost:8000/mcp
python client/test_local.py https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html
kill %1

./scripts/02_build_push.sh mcp         # imagem ARM64 do servidor MCP -> ECR
./scripts/04_deploy_mcp_runtime.sh     # Runtime MCP com JWT; imprime a URL MCP
source scripts/get_token.sh            # cria usuário no Cognito, exporta BEARER_TOKEN (60 min) e AGENT_ARN
python client/test_remote.py https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html
```

No Claude Code: copie `.mcp.json.example` para `.mcp.json`, ponha a URL impressa no bloco `crawler-aws`
e peça *"use crawl_site em https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html com 3 páginas"*.

Como foi validado em 2026-12-14, sem tocar em nenhuma configuração existente: um arquivo temporário fora do repositório
com só o bloco `crawler-aws` (URL real do Runtime, cabeçalho `Bearer ${BEARER_TOKEN}` literal) e o Claude Code em modo
não interativo, com `BEARER_TOKEN` só no ambiente do processo:

```bash
claude -p "Use exclusivamente a ferramenta crawl_site do servidor remoto crawler-aws ..." \
  --mcp-config /caminho/temporario/mcp-crawler-aws.json --strict-mcp-config \
  --tools "" --allowedTools "mcp__crawler-aws__crawl_site" --disallowedTools "WebSearch,WebFetch" \
  --output-format stream-json --verbose
```

O `stream-json` registra o `tool_use` e o `tool_result` da chamada, que dá para cruzar com o JSONL no S3, a sessão do
browser e o log do Runtime. Gere o token logo antes: ele vale 60 min. Apague o arquivo temporário no fim.

**O que observar:** diferença entre os dois jeitos de usar o mesmo crawler na AWS (agente próprio vs. ferramenta MCP para um assistente).

## Ideias de experimentos extras

1. `wait_until="domcontentloaded"` vs `"networkidle"` em sites SPA.
2. 20 páginas e o tempo de sessão no CloudWatch (namespace `bedrock-agentcore`).
3. Várias invocações em paralelo (`runtimeSessionId` diferentes) e o efeito no custo.
4. Ferramenta `screenshot` (`page.screenshot()`) ou extração em Markdown.
5. Trocar Nova 2 Lite por Claude Haiku 4.5 (`MODEL_ID`) e comparar qualidade e custo.

## Fase final — Teardown

```bash
./scripts/99_teardown.sh
```

O script encerra sessões do browser, apaga os stacks, esvazia o bucket, apaga os log groups `/aws/bedrock-agentcore/runtimes/lab01crawler_*`
e chama `scripts/clean_local.sh` (remove `output/`, `.last_image*`, `__pycache__` e `*.log`). O lab fica limpo para a próxima execução.

Depois registre o custo real em [cost.md](cost.md) e mude `status` e `cost_actual_usd` no README.
