# Arquitetura de referência

Todos os labs são variações deste desenho. O que muda de um lab para outro é o bloco
"serviço em teste" e as ferramentas MCP que o agente recebe.

```mermaid
flowchart LR
    subgraph DEV["Máquina de desenvolvimento"]
        IDE["Claude Code / Kiro"]
        DEVMCP["MCPs da AWS para dev<br/>docs · pricing · billing · AWS MCP Server"]
        IDE --> DEVMCP
    end

    subgraph AWS["Conta AWS (tags project=aws-labs, lab=NN-slug)"]
        subgraph LAB["Amazon Bedrock AgentCore Runtime"]
            AGENT["Agente Strands<br/>agent/app.py"]
        end
        LABMCP["Servidor MCP do lab<br/>(opcional, também no Runtime)"]
        BEDROCK["Amazon Bedrock<br/>(modelo do agente)"]
        SVC["Serviço em teste"]
        STORE["S3 / logs / métricas"]
        CE["Cost Explorer<br/>custo real por tag"]
    end

    AWSMCP["AWS Knowledge MCP<br/>e outros MCPs da AWS"]
    AGENT -- MCP --> LABMCP
    AGENT -- MCP --> AWSMCP
    IDE -. InvokeAgentRuntime .-> AGENT
    AGENT --> BEDROCK
    LABMCP --> SVC
    AWSMCP --> SVC
    SVC --> STORE
    DEVMCP -. estimativa e custo .-> CE
```

## Camadas

| Camada | Papel | Padrão |
|---|---|---|
| Desenvolvimento | Escrever o lab, consultar docs, estimar e conferir custo | Claude Code ou Kiro com os MCPs de [mcp-servers.md](mcp-servers.md) |
| Agente | Orquestrar o teste com linguagem natural e ferramentas | Strands Agents + `BedrockModel`, publicado no **AgentCore Runtime** (`agent/app.py`, `agent/Dockerfile`, `infra/agent.yaml`) |
| Ferramentas | Dar ao agente acesso ao serviço em teste | Servidores MCP: os da AWS quando existem, um próprio do lab quando o conceito é justamente construir um |
| Serviço em teste | O conceito que o lab quer entender | Varia por lab |
| Infra | Criar e destruir tudo de forma repetível | CloudFormation em `infra/`, scripts em `scripts/` |
| Observação | Medir o que aconteceu | CloudWatch, saída em S3 ou `output/`, métricas do Strands (`result.metrics`) |

## Fases padrão

```mermaid
flowchart LR
    F0["0 · Preparação<br/>brief + estimativa"] --> F1["1 · Conceito<br/>sem deploy"]
    F1 --> F2["2 · Agente Strands<br/>local (teste)"]
    F2 --> F3["3 · Infra + agente<br/>no AgentCore Runtime"]
    F3 --> FR["Resultados"]
    FR --> FC["Custo real<br/>+ teardown"]
```

| Fase | Objetivo | Saída esperada |
|---|---|---|
| 0. Preparação | Escrever o brief, conferir pré-requisitos, estimar custo | README com brief; `docs/cost.md` com estimativa |
| 1. Conceito | Provar o conceito com o mínimo de recursos (serviço gerenciado, sem infra própria) | Primeira execução e primeiras observações |
| 2. Agente local | Testar o agente Strands com o mesmo código que vai para o Runtime | Conversa de exemplo, tokens |
| 3. Agente na AWS | Criar a infra via IaC e publicar o agente no AgentCore Runtime | Stacks criados, agente respondendo via `InvokeAgentRuntime` |
| Resultados | Consolidar números, prints e conclusões | `docs/results.md` |
| Custo e teardown | Remover tudo, conferir sobras, medir custo real | `docs/cost.md` completo |

Um lab pode ter mais fases no meio (ex.: "MCP local" antes de "MCP no Runtime"). Ele só não pode
pular a fase 0 nem terminar sem teardown e custo real.

## Diagramas

Cada lab documenta a sua variação deste desenho com quatro diagramas: arquitetura com ícones
oficiais da AWS, sequência, estados e fluxograma. Ver [CONVENTIONS.md](../../CONVENTIONS.md#diagramas-obrigatórios).

## Decisões padrão (e quando fugir delas)

- **CloudFormation** é o padrão porque o template mostra cada recurso de forma explícita, o que ajuda no artigo.
  Use CDK quando o lab for sobre CDK ou quando o template passar de ~400 linhas.
- **Strands Agents no AgentCore Runtime** é o padrão de agente. Outro framework ou outro host só se o lab for uma comparação.
- **Modelo barato por padrão**: Amazon Nova 2 Lite (`us.amazon.nova-2-lite-v1:0`), sem assinatura do Marketplace e
  funcionando em contas membro de Organizations. Claude Haiku 4.5 é a alternativa (via `MODEL_ID`) quando o lab precisa
  de raciocínio melhor em várias etapas. Troque quando a qualidade do modelo for parte do teste.
- **Região us-east-1** por ter os serviços novos primeiro. Anote no front matter se mudar.
