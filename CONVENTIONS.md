# Convenções

Regras que todo lab segue. Elas existem para que qualquer lab possa ser repetido, comparado
com os outros e transformado em artigo sem precisar de contexto externo.

## 1. Identidade do lab

| Item | Regra | Exemplo |
|---|---|---|
| Repositório | `aws-lab-NN-slug`, público, criado a partir do `aws-labs-template` (NN com dois dígitos, slug em kebab-case, inglês) | `aws-lab-01-agentcore-browser-crawler` |
| `id` | `NN-slug` (o nome do repositório sem `aws-lab-`) | `01-agentcore-browser-crawler` |
| Prefixo de recursos | `labNN` + palavra curta, só minúsculas e números, até 16 caracteres | `lab01crawler` |
| Stacks CloudFormation | `<prefixo>-<parte>` | `lab01crawler-base`, `lab01crawler-runtime` |
| Tags obrigatórias | `project=aws-labs`, `lab=<id>` em todo recurso e stack | `lab=01-agentcore-browser-crawler` |

Números não são reaproveitados. Um lab abandonado vira `arquivado`, não é apagado.

A série usa três tipos de repositório: o hub [`aws-labs`](https://github.com/marciozampiron/aws-labs) (índice com link,
status e custo de cada lab), o [`aws-labs-template`](https://github.com/marciozampiron/aws-labs-template) e um
repositório por lab. Lab novo: **Use this template** e `./tools/init_lab.sh NN slug "Título"`; depois, a linha no índice do hub.

## 2. Metadados (front matter do README do lab)

O `README.md` de todo lab começa com este bloco YAML. O `tools/check_lab.py` valida os campos.

```yaml
---
id: 01-agentcore-browser-crawler
title: "Crawler de sites com AgentCore Browser, MCP e Strands"
status: planejado            # planejado | em-andamento | concluido | arquivado
concept: "Uma frase com o conceito testado"
services: [Amazon Bedrock AgentCore Browser, Amazon S3]
mcp_servers: [aws-documentation, aws-pricing]
region: us-east-1
iac: cloudformation          # cloudformation | cdk | nenhum
cost_estimate_usd: 0.50      # estimativa total do lab, antes de rodar
cost_actual_usd: null        # preencher depois do teardown
created: 2026-12-13
last_run: null               # data da última execução completa
tags: [agentcore, mcp, strands]
---
```

## 3. Estrutura e arquivos obrigatórios

| Arquivo | Obrigatório | Conteúdo |
|---|---|---|
| `README.md` | sim | front matter, brief (pergunta, hipótese, critério de sucesso), **casos de uso reais (no mínimo 5)**, resumo das fases, resultados, como rodar |
| `docs/architecture.md` | sim | os 4 diagramas (abaixo), tabela de componentes, decisões e alternativas |
| `docs/diagrams/` | sim | fontes e imagens dos 4 diagramas obrigatórios |
| `docs/steps.md` | sim | fases numeradas, cada uma com objetivo, comandos e "o que observar" |
| `docs/results.md` | sim | resultados por fase, métricas, problemas encontrados, conclusão |
| `docs/cost.md` | sim | estimativa, custo real, teardown e verificação de sobras |
| `scripts/env.sh` | sim | região, perfil, prefixo, nomes dos stacks |
| `scripts/99_teardown.sh` | sim (se cria recurso) | remove tudo, apaga os log groups do Runtime, lista o que sobrou pela tag `lab=<id>` e chama `clean_local.sh` |
| `scripts/clean_local.sh` | sim | apaga artefatos locais da execução (`output/`, `.last_image*`, `__pycache__`, `*.log`); o lab fica limpo depois de cada execução |
| `agent/` | sim | agente Strands: `agent.py` (lógica), `app.py` (entrypoint do AgentCore Runtime), `Dockerfile` |
| `client/invoke_agent.py` | sim | chama o agente publicado no Runtime |
| `infra/` | se cria recurso | templates CloudFormation (ou app CDK) |
| `requirements.txt` | sim | dependências Python com versão mínima |

Prints ficam em `docs/img/` com nome `fase-N-descricao.png`.

### Diagramas obrigatórios

Todo lab tem os quatro, em `docs/diagrams/`, embutidos em `docs/architecture.md`:

| Diagrama | Fonte (editar) | Imagem (gerada) | Ferramenta |
|---|---|---|---|
| Arquitetura com ícones oficiais da AWS | `architecture.py` | `architecture.png` | [diagrams](https://diagrams.mingrammer.com/) + `assets/aws-icons/` |
| Sequência de uma execução típica | `sequence.mmd` | `sequence.png` + bloco `mermaid` | Mermaid |
| Estados (agente, sessões, recursos) | `state.mmd` | `state.png` + bloco `mermaid` | Mermaid |
| Fluxograma de decisão | `flowchart.mmd` | `flowchart.png` + bloco `mermaid` | Mermaid |

Edite só as fontes e rode `./tools/render_diagrams.sh`. As imagens são versionadas
junto com as fontes, para o GitHub e o projeto de artigos lerem sem precisar renderizar.
Os diagramas Mermaid entram no `architecture.md` de dois jeitos: o **PNG** (aparece em qualquer
visualizador) e, logo abaixo, um bloco ` ```mermaid ` entre `<!-- mermaid:NOME -->` e `<!-- /mermaid:NOME -->`,
que o GitHub renderiza nativamente. O script preenche esse bloco a partir do `.mmd`. Não usamos SVG: o SVG do
Mermaid CLI usa `<foreignObject>`, que o preview do VS Code e vários leitores de Markdown não desenham.
Ícones novos: `./tools/add_aws_icon.sh <Nome>`.

## 4. Fases padrão

Os labs seguem esta ordem. As fases do meio variam por lab, mas a 0 e as duas últimas são sempre iguais.
Detalhes em [docs/guide/standard-architecture.md](docs/guide/standard-architecture.md).

| Fase | Nome | Gera custo? |
|---|---|---|
| 0 | Preparação e estimativa de custo | não |
| 1..N | Fases do lab, do local para a nuvem (sem deploy → infra → agente) | sim, a partir do primeiro deploy |
| N+1 | Resultados | não |
| N+2 | Custo real e teardown | não (remove o que gera custo) |

## 5. Código

- Python 3.11+, um `requirements.txt` por lab.
- Agentes: `strands-agents`, modelo via `BedrockModel`, id do modelo em variável de ambiente `MODEL_ID`.
  Padrão: **Amazon Nova 2 Lite** (`us.amazon.nova-2-lite-v1:0`, US$ 0,33 / US$ 2,75 por 1M tokens de entrada/saída
  em us-east-1). Não precisa de assinatura no AWS Marketplace, funciona em contas membro de AWS Organizations e
  custa ~3x menos na entrada que o Haiku. Preço em `MODEL_PRICE_IN` / `MODEL_PRICE_OUT` (US$ por 1M tokens).
  Alternativa opcional, quando o lab precisa de raciocínio melhor em várias etapas: **Claude Haiku 4.5**
  (`MODEL_ID=us.anthropic.claude-haiku-4-5-20251001-v1:0`, US$ 1 / US$ 5 por 1M). Modelos da Anthropic exigem
  assinatura no AWS Marketplace com forma de pagamento válida na conta pagadora (management account).
- **O agente roda na AWS, no Amazon Bedrock AgentCore Runtime** (container ARM64, `BedrockAgentCoreApp`,
  autenticação IAM). Rodar local é só a fase de teste, com o mesmo código.
- O agente devolve `usage` (tokens e custo estimado do modelo) em toda resposta.
- Ferramentas externas entram no agente como servidores MCP (`strands.tools.mcp.MCPClient`).
- Scripts bash com `set -euo pipefail`, numerados na ordem de execução (`01_`, `02_`, ..., `99_teardown.sh`).
- Nada de credenciais no repositório. Tokens e senhas só em variáveis de ambiente.
- **Os repositórios são públicos.** Número de conta, nome de perfil, ARNs, IDs de recursos, buckets com conta,
  e-mails, caminhos locais e logs brutos não entram no git; use marcadores (`<ACCOUNT_ID>`) e tarje os prints.
  Perfil e região ficam em `.labs.env` (ignorado pelo git). O `tools/check_lab.py` procura esses padrões no
  GitHub Actions a cada push.
- Limites de segurança no código (páginas, tokens, tempo) para evitar custo inesperado.

## 6. Custo (regra de ouro)

1. Nenhum deploy sem a estimativa preenchida em `docs/cost.md`.
2. Todo recurso com as tags do item 1, para o custo real sair por tag.
3. Teardown no mesmo dia da execução, salvo quando o lab justificar.
4. Custo real registrado em `docs/cost.md` e no front matter (`cost_actual_usd`).
5. Preços sempre com a data e o link da página oficial de preços.

Método completo em [docs/guide/cost-method.md](docs/guide/cost-method.md).

## 7. Estilo de escrita

- Português do Brasil, frases curtas, voz ativa. Termos de produto em inglês como a AWS escreve (`AgentCore Runtime`, não "Tempo de execução").
- Comandos sempre copiáveis em blocos ```` ```bash ````, a partir da pasta do lab.
- Toda afirmação sobre serviço AWS com link para a documentação oficial.
- Números com unidade e data: "US$ 0,0895 por vCPU-hora (dez/2026)".
- Resultados descrevem o que foi observado, não o que se esperava. Erros e becos sem saída também entram: são material de artigo.
- Diagramas: os quatro obrigatórios da seção 3, sempre com fonte versionada.
