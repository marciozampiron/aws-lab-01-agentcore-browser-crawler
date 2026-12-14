---
id: 01-agentcore-browser-crawler
title: "Agente Strands com AgentCore Browser no AgentCore Runtime"
status: em-andamento         # planejado | em-andamento | concluido | arquivado
concept: "Agente Strands rodando no AgentCore Runtime que navega na web pelo AgentCore Browser"
services: [Amazon Bedrock AgentCore Browser, Amazon Bedrock AgentCore Runtime, Amazon Bedrock, Amazon S3, Amazon Cognito, Amazon ECR]
mcp_servers: [aws-knowledge, aws-documentation, aws-pricing, bedrock-agentcore, crawler (próprio)]
region: us-east-1
iac: cloudformation          # cloudformation | cdk | nenhum
cost_estimate_usd: 0.50      # ver docs/cost.md
cost_actual_usd: null        # faturado pendente (última consulta ao Cost Explorer: 2026-12-14 03:39 UTC, sem Bedrock/AgentCore); uso estimado ~0.12 com o teste de 10 páginas
created: 2026-12-13
last_run: 2026-12-14
model: us.amazon.nova-2-lite-v1:0   # padrão; Claude Haiku 4.5 é opcional via MODEL_ID
tags: [agentcore, browser, crawler, mcp, strands, playwright]
---

# Lab 01: Agente Strands com AgentCore Browser no AgentCore Runtime

> Um agente Strands hospedado no AgentCore Runtime que navega em sites reais com o AgentCore Browser, consulta a documentação da AWS por MCP e responde com fontes. Tudo roda na AWS.

## Brief

| | |
|---|---|
| **Pergunta** | Dá para dar a um agente a capacidade de navegar em sites reais sem rodar nenhum navegador local, com isolamento, gravação e custo baixo? |
| **Hipótese** | Um agente Strands no AgentCore Runtime, com o crawler como ferramenta e o AgentCore Browser como navegador, responde perguntas sobre sites reais pagando só pelo tempo de uso. O mesmo crawler, exposto como servidor MCP no Runtime, serve também Claude Code e Kiro. |
| **Por que importa** | Agentes que pesquisam na web precisam de um navegador seguro, auditável e escalável. Rodar Chromium em container próprio é trabalhoso e arriscado. |
| **Critério de sucesso** | (1) crawl de 10 páginas pelo terminal; (2) agente no AgentCore Runtime responde uma pergunta citando páginas que ele mesmo leu; (3) servidor MCP no Runtime usado pelo Claude Code; (4) custo total abaixo de US$ 1. |
| **Fora do escopo** | Sites com login, CAPTCHA, crawl em larga escala, AgentCore Gateway. |

## Casos de uso reais

Cinco cenários de negócio em que esta arquitetura (agente Strands no AgentCore Runtime + AgentCore Browser
+ MCP) resolve um problema real. Em todos, o navegador roda isolado na AWS, cada sessão pode ser gravada
para auditoria e o custo é só pelo tempo de uso.

| # | Caso | Problema | Como este lab resolve | O que mudar no lab |
|---|---|---|---|---|
| 1 | **Monitoramento de preços da concorrência** (varejo, e-commerce) | Preços e promoções mudam várias vezes por dia em sites com JavaScript pesado; APIs não existem ou são bloqueadas. | O agente visita as páginas de produto com um navegador real (renderiza SPA), extrai preço, estoque e promoção e grava o histórico em JSONL no S3. | Agendar `InvokeAgentRuntime` com EventBridge Scheduler; ferramenta `extract_price` com seletores por site; resultados no Athena/QuickSight; alerta via SNS quando o preço cai. |
| 2 | **Acompanhamento regulatório e de compliance** (bancos, saúde, jurídico) | Times precisam saber quando o Banco Central, a ANVISA, a CVM ou um diário oficial publicam norma nova, e provar quando viram. | Crawl diário das páginas de normas; o modelo resume o que mudou e classifica o impacto; a **gravação da sessão** no S3 serve de evidência de auditoria. | Guardar o hash do texto por URL (DynamoDB) para detectar mudança; prompt de classificação por área; retenção do bucket maior que 30 dias. |
| 3 | **Ingestão de documentação para RAG** (suporte, engenharia, base de conhecimento) | Assistentes internos respondem errado porque a base não acompanha docs de fornecedores e wikis públicas. | `crawl_site` percorre o portal de docs respeitando `robots.txt` e deixa o texto limpo no S3, pronto para uma Knowledge Base do Bedrock. | Extrair Markdown em vez de texto; apontar `crawls/` como fonte de uma Bedrock Knowledge Base (com S3 Vectors) e sincronizar por agenda. |
| 4 | **Due diligence e pesquisa de fornecedores** (compras, M&A, vendas B2B) | Analistas gastam horas abrindo sites de empresas para montar fichas com produtos, clientes, certificações e notícias. | O analista pergunta em linguagem natural ("monte a ficha da empresa X"); o agente navega no site, cruza com a documentação pública e responde **com as fontes**. | Exposto pela fase 4 (MCP) no Claude Code/Kiro ou num chat interno; prompt com o modelo de ficha; Haiku 4.5 quando a síntese pedir mais raciocínio. |
| 5 | **Teste sintético e verificação de conteúdo publicado** (marketing, produto, SRE) | Depois de cada deploy ou campanha, alguém precisa conferir se páginas, links e textos estão no ar e corretos. | O agente abre as páginas críticas como um usuário, confere título, status HTTP, links quebrados e textos obrigatórios e devolve um relatório; o replay mostra exatamente o que o navegador viu. | Lista de URLs e regras por página; disparo pelo pipeline de CI/CD após o deploy; falha do pipeline se o relatório tiver erro. |

> Use só em sites que você tem permissão de acessar e respeite os termos de uso de cada um. Para sites com login,
> a evolução natural é o AgentCore Identity + perfis de browser, fora do escopo deste lab.

## Visão geral

![Arquitetura](docs/diagrams/architecture.png)

O agente (`agent/`) usa Strands com o modelo Amazon Nova 2 Lite no Bedrock (Claude Haiku 4.5 é opcional via `MODEL_ID`) e tem três tipos de ferramenta:
`fetch_page` e `crawl_site` (o crawler deste lab, que abre uma sessão no AgentCore Browser e navega via
Playwright/CDP) e `aws_kb_*` (AWS Knowledge MCP Server). Ele roda no AgentCore Runtime e é chamado com
`InvokeAgentRuntime`. O mesmo crawler também vira um servidor MCP no Runtime para clientes como o Claude Code.
Diagramas de arquitetura, sequência, estados e fluxo em [docs/architecture.md](docs/architecture.md).

## Fases

| Fase | O que faz | Onde roda | Cria recurso? | Detalhes |
|---|---|---|---|---|
| 0 | Preparação e estimativa | — | não | [steps](docs/steps.md#fase-0--preparação) |
| 1 | Crawler pelo terminal com o browser gerenciado `aws.browser.v1` | script local, browser na AWS | não (só sessões) | [steps](docs/steps.md#fase-1--crawler-pelo-terminal) |
| 2 | Agente Strands local (mesmo código que vai para o Runtime) | agente local, browser na AWS | não | [steps](docs/steps.md#fase-2--agente-strands-local) |
| 3 | Infra + agente Strands no AgentCore Runtime | **tudo na AWS** | sim | [steps](docs/steps.md#fase-3--agente-strands-no-agentcore-runtime) |
| 4 | Crawler como servidor MCP no AgentCore Runtime (Claude Code / Kiro) | **tudo na AWS** | sim | [steps](docs/steps.md#fase-4--servidor-mcp-no-agentcore-runtime) |
| — | Resultados | — | — | [results](docs/results.md) |
| — | Custo e teardown | — | remove | [cost](docs/cost.md) |

## Rodar rápido

```bash
git clone https://github.com/marciozampiron/aws-lab-01-agentcore-browser-crawler.git
cd aws-lab-01-agentcore-browser-crawler
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt       # não precisa "playwright install": o browser é remoto
source scripts/env.sh                 # confira AWS_PROFILE e AWS_REGION

python -m crawler.cli https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html --max-pages 3 --max-depth 1   # fase 1
python -m agent.crawler_agent "Leia https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html e resuma em 5 tópicos o que o artigo ensina"  # fase 2

./scripts/01_deploy_base.sh && ./scripts/02_build_push.sh agent && ./scripts/03_deploy_agent.sh  # fase 3
python client/invoke_agent.py "Leia https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html e resuma em 5 tópicos o que o artigo ensina"

./scripts/99_teardown.sh   # SEMPRE: apaga stacks, log groups e artefatos locais (clean_local.sh)
```

## Estrutura

| Caminho | O que é |
|---|---|
| `crawler/core.py` | Crawler BFS: 1 sessão do browser, robots.txt, delay, salva JSONL local ou S3 |
| `crawler/cli.py` | Fase 1: crawler pelo terminal |
| `agent/crawler_agent.py` | Agente Strands: modelo, ferramentas `fetch_page`/`crawl_site`, AWS Knowledge MCP |
| `agent/app.py` | Entrypoint do AgentCore Runtime (`BedrockAgentCoreApp`, porta 8080) |
| `agent/Dockerfile` | Imagem ARM64 do agente |
| `mcp_server/server.py` | Fase 4: ferramentas MCP `fetch_page` e `crawl_site` (+ `/ping`) |
| `mcp_server/Dockerfile` | Imagem ARM64 do servidor MCP |
| `infra/base.yaml` | S3, browser customizado com gravação, Cognito, ECR, role de execução (Bedrock, browser, S3) |
| `infra/agent.yaml` | Runtime do agente (protocolo HTTP, auth IAM) |
| `infra/runtime.yaml` | Runtime do servidor MCP (protocolo MCP, auth JWT) |
| `scripts/` | `env.sh`, `01_deploy_base.sh`, `02_build_push.sh agent\|mcp`, `03_deploy_agent.sh`, `04_deploy_mcp_runtime.sh`, `get_token.sh`, `99_teardown.sh`, `clean_local.sh` |
| `client/` | `invoke_agent.py` (agente no Runtime), testes do MCP local e remoto |
| `docs/diagrams/` | Fontes e imagens dos diagramas (arquitetura, sequência, estados, fluxo) |
| `.mcp.json.example` | Config para Claude Code: MCPs da AWS + o crawler (stdio local ou HTTP remoto) |
| `tools/` | `check_lab.py` (convenções + dados sensíveis, roda no GitHub Actions), `render_diagrams.sh`, `cost_report.sh`, `add_aws_icon.sh` |
| `docs/guide/` | Guias da série: arquitetura padrão, MCPs, método de custo, guia para artigos |
| `CONVENTIONS.md` | Regras comuns a todos os labs ([índice da série](https://github.com/marciozampiron/aws-labs)) |

## Resultados (fases 1 a 3 em 2026-12-13, fase 4 e teste complementar de 10 páginas em 2026-12-14, us-east-1)

| Fase | Resultado |
|---|---|
| 1. Crawler pelo terminal | 2026-12-13: 3 páginas do blog, 0 erros, ~20 s (quase tudo abertura/fechamento da sessão do browser). Teste complementar em 2026-12-14 no site de treino `books.toscrape.com`: 10 páginas distintas, todas HTTP 200, 0 erros, 41 s, sessão encerrada |
| 2. Agente local | Resumo correto do artigo em 5 tópicos, 23,6 s, ~8,8 mil tokens, US$ 0,006 |
| 3. Agente no AgentCore Runtime | Mesma pergunta em 23,7 s e US$ 0,006 (sem latência extra); crawl de 3 páginas em ~27 s com JSONL no S3 e replay gravado |
| 4. Servidor MCP no Runtime | 2026-12-14: `crawl_site` chamado pelo cliente Python (30 s) e pelo Claude Code com o servidor remoto `crawler-aws` (36 s); nas duas chamadas, 3 páginas HTTP 200, 0 erros, JSONL no S3 e sessão do browser encerrada. O modelo foi o do Claude Code, não o Nova 2 Lite. Kiro não foi testado |

### Critérios de sucesso (conferidos em 2026-12-14)

| Critério | Situação |
|---|---|
| (1) crawl de 10 páginas pelo terminal | atingido no teste complementar de 2026-12-14 (`books.toscrape.com`, 10 páginas distintas, HTTP 200, 0 erros, uma única execução). A fase 1 original no blog observou 3 páginas; o blog só tem 5 páginas públicas rastreáveis, por isso a troca de domínio |
| (2) agente no Runtime responde citando páginas que leu | atingido (fase 3) |
| (3) servidor MCP no Runtime usado pelo Claude Code | atingido (fase 4, 2026-12-14) |
| (4) custo total abaixo de US$ 1 | provável pela estimativa de uso (~US$ 0,12 com o teste de 10 páginas), **faturado pendente** no Cost Explorer |

Três correções saíram da execução: permissão de leitura no container, `libatomic1` para o Playwright em ARM64
e `BUILD_NETWORK=host` no build. Detalhes, problemas e conclusões em [docs/results.md](docs/results.md).

### Prints do console

| | |
|---|---|
| ![Agentes no AgentCore](docs/img/fase-3-runtime-lista.png) | ![Sessões do browser](docs/img/fase-3-browser-sessoes.png) |
| ![Replay da sessão](docs/img/fase-3-replay-sessao.png) | ![Logs no CloudWatch](docs/img/fase-3-cloudwatch-logs.png) |

Todos os 8 prints, com legendas, em [docs/results.md](docs/results.md#prints-do-console-fase-3).

## Custo

Estimativa: **~US$ 0,50** para o lab inteiro. Estimado pelo uso em 2026-12-13: **~US$ 0,07** na primeira execução
das fases 1 a 3 e **~US$ 0,08** no total com a repetição da fase 3 para os prints (os US$ 0,08 incluem os US$ 0,07).
A fase 4 (2026-12-14) acrescenta ~US$ 0,01 de uso na AWS e ~US$ 0,03 de consultas pagas à API do Cost Explorer,
somando ~US$ 0,12. O teste complementar de 10 páginas (2026-12-14, uma sessão de ~39 s do browser gerenciado)
acrescenta ~US$ 0,002, e o total estimado continua em **~US$ 0,12** (US$ 0,122 sem arredondar). O valor faturado ainda
não está consolidado: a última consulta, em 2026-12-14 às 03:39 UTC, trouxe todos os dias como `Estimated` e ainda sem
Bedrock e AgentCore. Com Claude Haiku 4.5 o modelo custaria ~3x mais.
Teardown completo nas duas datas: nada ficou na conta. Detalhes em [docs/cost.md](docs/cost.md).

## Uso responsável

O crawler respeita `robots.txt`, espera 1 s entre páginas e limita `crawl_site` a 25 páginas e
profundidade 2. Só rode em sites que você tem permissão de acessar e respeite os termos de uso deles.

## Referências

- [AgentCore Browser](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool.html)
- [Quickstart com Playwright](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-quickstart-playwright.html)
- [MCP no AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-mcp.html)
- [Preços do AgentCore](https://aws.amazon.com/bedrock/agentcore/pricing/)
- [Strands Agents no AgentCore Runtime](https://strandsagents.com/latest/documentation/docs/user-guide/deploy/deploy_to_bedrock_agentcore/)
- [AWS Knowledge MCP Server](https://awslabs.github.io/mcp/servers/aws-knowledge-mcp-server)
- [Strands Agents: MCP tools](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/tools/mcp-tools/)
