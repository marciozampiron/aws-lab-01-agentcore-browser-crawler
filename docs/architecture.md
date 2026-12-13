# Arquitetura: Crawler com AgentCore Browser, MCP e Strands

O agente Strands e o crawler rodam **na AWS**, dentro do **AgentCore Runtime**. O crawler usa o
**AgentCore Browser** (Chrome isolado gerenciado pela AWS) para navegar. Nada de navegador ou agente
precisa rodar na sua máquina; ela só chama `InvokeAgentRuntime`.

Os diagramas ficam em [`diagrams/`](diagrams/). As fontes (`.py` e `.mmd`) são a verdade; os PNGs e os blocos
`mermaid` abaixo de cada imagem são gerados com `./tools/render_diagrams.sh`. O PNG aparece em qualquer
visualizador; o bloco `mermaid` é renderizado nativamente pelo GitHub.

## 1. Arquitetura (ícones oficiais da AWS)

![Arquitetura do lab 01](diagrams/architecture.png)

Fonte: [`diagrams/architecture.py`](diagrams/architecture.py) (biblioteca [diagrams](https://diagrams.mingrammer.com/) + [AWS Architecture Icons](https://aws.amazon.com/architecture/icons/) em `assets/aws-icons/`).

## 2. Sequência de uma pergunta

![Diagrama de sequência](diagrams/sequence.png)

Fonte: [`diagrams/sequence.mmd`](diagrams/sequence.mmd).

<!-- mermaid:sequence (gerado por tools/render_diagrams.sh a partir do .mmd; não edite aqui) -->
```mermaid
sequenceDiagram
    autonumber
    actor U as Usuário (invoke_agent.py)
    participant RT as AgentCore Runtime<br/>Agente Strands
    participant LLM as Amazon Bedrock<br/>Nova 2 Lite
    participant KB as AWS Knowledge<br/>MCP Server
    participant BR as AgentCore Browser
    participant WEB as Site alvo
    participant S3 as Amazon S3

    U->>RT: InvokeAgentRuntime {prompt} (SigV4)
    RT->>LLM: Converse (prompt + ferramentas)
    LLM-->>RT: toolUse crawl_site(start_url, max_pages)
    RT->>BR: StartBrowserSession
    BR-->>RT: sessionId + WebSocket CDP assinado
    loop BFS até max_pages
        RT->>BR: page.goto(url) via CDP
        BR->>WEB: HTTP GET
        WEB-->>BR: HTML
        BR-->>RT: título, texto, links
    end
    RT->>BR: StopBrowserSession (para de cobrar)
    RT->>S3: PutObject crawls/host/ts.jsonl
    RT->>LLM: Converse (toolResult com resumo)
    opt dúvida sobre serviço AWS
        LLM-->>RT: toolUse aws_kb_search_documentation
        RT->>KB: MCP tools/call (HTTPS)
        KB-->>RT: trechos da documentação
        RT->>LLM: Converse (toolResult)
    end
    LLM-->>RT: resposta final
    RT-->>U: {answer, usage: tokens e custo}
```
<!-- /mermaid:sequence -->

## 3. Estados do agente e da sessão do browser

![Diagrama de estados](diagrams/state.png)

Fonte: [`diagrams/state.mmd`](diagrams/state.mmd).

<!-- mermaid:state (gerado por tools/render_diagrams.sh a partir do .mmd; não edite aqui) -->
```mermaid
stateDiagram-v2
    direction LR
    [*] --> Ocioso: Runtime publicado
    Ocioso --> Iniciando: InvokeAgentRuntime (cold start)
    Iniciando --> Pensando: container pronto (/ping Healthy)
    Ocioso --> Pensando: invocação com microVM ativa

    state "Sessão do AgentCore Browser" as Sessao {
        [*] --> Abrindo: StartBrowserSession
        Abrindo --> Navegando: CDP conectado
        Navegando --> Navegando: próxima URL da fila
        Navegando --> Encerrada: fila vazia ou max_pages
        Navegando --> Encerrada: erro ou timeout (15 min)
        Encerrada --> [*]: StopBrowserSession
    }

    Pensando --> Sessao: toolUse fetch_page / crawl_site
    Sessao --> Pensando: toolResult
    Pensando --> ConsultandoDocs: toolUse aws_kb_*
    ConsultandoDocs --> Pensando: toolResult
    Pensando --> Respondendo: stopReason end_turn
    Respondendo --> Ocioso: resposta enviada
    Ocioso --> [*]: sessão do Runtime expira por inatividade
```
<!-- /mermaid:state -->

## 4. Fluxograma de decisão do agente e do crawler

![Fluxograma](diagrams/flowchart.png)

Fonte: [`diagrams/flowchart.mmd`](diagrams/flowchart.mmd).

<!-- mermaid:flowchart (gerado por tools/render_diagrams.sh a partir do .mmd; não edite aqui) -->
```mermaid
flowchart TD
    A([Pergunta do usuário]) --> B[Agente Strands monta o prompt<br/>com as ferramentas disponíveis]
    B --> C{O modelo precisa<br/>de dados externos?}
    C -- não --> R([Responde com as fontes])
    C -- página da web --> D{Uma URL ou<br/>várias páginas?}
    C -- docs AWS --> K[aws_kb_search_documentation<br/>AWS Knowledge MCP] --> B
    D -- uma --> F[fetch_page]
    D -- várias --> G[crawl_site<br/>limites: 10 páginas, profundidade 2]
    F --> S[Abre sessão no AgentCore Browser]
    G --> S
    S --> Q{Próxima URL na fila<br/>e abaixo do limite?}
    Q -- não --> X[Fecha a sessão<br/>StopBrowserSession]
    Q -- sim --> RB{robots.txt permite?}
    RB -- não --> Q
    RB -- sim --> N[Navega e extrai título, texto e links]
    N --> L[Enfileira links do mesmo domínio<br/>se profundidade < máx] --> W[espera 1 s] --> Q
    X --> J[Salva JSONL no S3] --> B
```
<!-- /mermaid:flowchart -->

## Componentes

| Componente | Serviço / tecnologia | Papel no lab | Onde está |
|---|---|---|---|
| Agente | Strands Agents 1.69 + `BedrockAgentCoreApp` | Decide quando navegar e quando consultar docs; roda no Runtime | `agent/crawler_agent.py`, `agent/app.py` |
| Runtime do agente | `AWS::BedrockAgentCore::Runtime`, protocolo HTTP, auth IAM | Hospeda o container do agente; cobra só enquanto processa | `infra/agent.yaml`, `agent/Dockerfile` |
| Crawler | Python, Playwright, SDK `bedrock-agentcore` | BFS com 1 sessão de browser, robots.txt, delay, limites | `crawler/core.py` |
| Browser | AgentCore Browser customizado (ou `aws.browser.v1`) | Chrome isolado, Live View, gravação em S3 | `infra/base.yaml` |
| Modelo | Amazon Bedrock, Amazon Nova 2 Lite (`us.amazon.nova-2-lite-v1:0`); alternativa: Claude Haiku 4.5 | Raciocínio do agente | `MODEL_ID`, `MODEL_PRICE_IN/OUT` |
| Docs AWS | AWS Knowledge MCP Server (`https://knowledge-mcp.global.api.aws`) | Ferramentas `aws_kb_*` do agente, sem credencial | `agent/crawler_agent.py` |
| Servidor MCP (fase 4) | MCP SDK 2.x no AgentCore Runtime, JWT Cognito | Expõe o mesmo crawler para Claude Code / Kiro | `mcp_server/`, `infra/runtime.yaml` |
| Autenticação MCP | Amazon Cognito | Token JWT de 60 min para o servidor MCP | `infra/base.yaml`, `scripts/get_token.sh` |
| Imagens | Amazon ECR (ARM64, scan on push, 6 imagens) | `agent-*` e `mcp-*` | `infra/base.yaml` |
| Armazenamento | Amazon S3 (SSE, sem acesso público, expira em 30 dias) | `crawls/*.jsonl` e `recordings/` | `infra/base.yaml` |
| Observabilidade | CloudWatch Logs / métricas `bedrock-agentcore` | Logs do Runtime, tempo de sessão | automático |

## Fluxo de uma pergunta (resumo do diagrama de sequência)

1. `client/invoke_agent.py` chama `InvokeAgentRuntime` com SigV4 (suas credenciais IAM).
2. O Runtime entrega o payload ao `agent/app.py`, que cria o agente Strands.
3. O modelo pede `crawl_site`; o crawler abre **uma** sessão no AgentCore Browser e navega via CDP.
4. Ao terminar, fecha a sessão (para de cobrar), salva o JSONL no S3 e devolve o resumo ao modelo.
5. Se precisar, o modelo consulta a documentação da AWS pelo AWS Knowledge MCP.
6. O agente responde com as fontes e o uso de tokens/custo.

## Decisões e alternativas

| Decisão | Por quê | Alternativa considerada |
|---|---|---|
| Crawler embutido no agente (tools Python) | Uma chamada de rede a menos; agente e crawler escalam juntos | Agente chamando o servidor MCP do crawler (fica para a fase 4, como opção) |
| Browser remoto (AgentCore) | Isolamento, sem Chromium no container, Live View e gravação | Chromium no próprio container ou em Lambda/Fargate |
| Uma sessão de browser por chamada de ferramenta | Sessão cobra por tempo; fechar logo evita custo | Manter sessão aberta entre perguntas (mais rápido, mais caro) |
| Agente com auth IAM, MCP com JWT | O agente é chamado por scripts com credencial AWS; o MCP por clientes que só mandam header | JWT nos dois |
| AWS Knowledge MCP remoto | Oficial, sem credencial, sem subprocesso `uvx` dentro do container | `awslabs.aws-documentation-mcp-server` via stdio |
| CloudFormation | Template mostra cada recurso para o artigo | CDK, starter toolkit do AgentCore |
| Nova 2 Lite | Barato (US$ 0,33/2,75 por 1M), sem assinatura do Marketplace, funciona em conta membro de Organization; a tarefa é ler e resumir | Claude Haiku 4.5 (US$ 1/5 por 1M; segue melhor pedidos com várias etapas, exige Marketplace) |

## Segurança

- Uma role de execução para os dois Runtimes, com menor privilégio: só os browsers do lab, só `crawls/` do bucket, só `bedrock:InvokeModel*`.
- Bucket sem acesso público, criptografado, expira em 30 dias.
- Agente com autenticação IAM (SigV4); servidor MCP com JWT do Cognito (usuários criados só por admin).
- Limites no código (`MAX_PAGES_LIMIT=10`, `MAX_DEPTH_LIMIT=2`, prompt até 4000 caracteres) contra custo e abuso.
- Containers rodam com usuário sem privilégio; o crawler respeita `robots.txt`.
