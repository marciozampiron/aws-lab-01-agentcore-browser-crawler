# Servidores MCP da AWS

Usamos MCP em dois lugares:

1. **No desenvolvimento** (Claude Code / Kiro): pesquisar documentação, estimar preço, conferir custo e inspecionar a conta.
   A configuração está em [`.mcp.json.example`](../../.mcp.json.example): copie para `.mcp.json` na raiz e ajuste `AWS_PROFILE`.
2. **Dentro dos agentes Strands**, como ferramentas: o agente recebe um `MCPClient` por servidor.

Catálogo oficial: [awslabs/mcp](https://github.com/awslabs/mcp) e [AWS MCP Server](https://docs.aws.amazon.com/aws-mcp/latest/userguide/what-is-mcp-server.html).

## Servidores que usamos

| Nome no `.mcp.json` | Pacote / endpoint | Para quê | Escreve na conta? |
|---|---|---|---|
| `aws-mcp` | `https://aws-mcp.us-east-1.api.aws/mcp` via [`mcp-proxy-for-aws`](https://github.com/aws/mcp-proxy-for-aws) | Servidor gerenciado pela AWS: APIs, docs, SOPs. Autenticação IAM (SigV4), auditado no CloudTrail | só se não usar `--read-only` |
| `aws-knowledge` (nos agentes) | `https://knowledge-mcp.global.api.aws` ([docs](https://awslabs.github.io/mcp/servers/aws-knowledge-mcp-server)) | Documentação, What's New, disponibilidade regional. Remoto, gerenciado pela AWS, **sem autenticação**: ideal para agentes no AgentCore Runtime | não |
| `aws-documentation` | `awslabs.aws-documentation-mcp-server` | Buscar e ler a documentação oficial | não |
| `aws-pricing` | `awslabs.aws-pricing-mcp-server` | Preços por serviço e região para a estimativa (fase 0) | não |
| `billing-cost-management` | `awslabs.billing-cost-management-mcp-server` | Cost Explorer, budgets, custo real por tag | não |
| `bedrock-agentcore` | `awslabs.amazon-bedrock-agentcore-mcp-server` | Docs e guias do AgentCore | não |

Regra: no desenvolvimento, os MCPs rodam em **modo somente leitura**. Deploy e teardown são
feitos pelos scripts do lab, que ficam versionados e são revisados antes de rodar.

## Uso em um agente Strands

```python
from mcp import StdioServerParameters, stdio_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

# MCP remoto da AWS, sem credencial: funciona igual local e no AgentCore Runtime
aws_kb = MCPClient(url="https://knowledge-mcp.global.api.aws", prefix="aws_kb")

# MCP local via stdio (só faz sentido fora do Runtime, precisa de uvx)
docs = MCPClient(
    lambda: stdio_client(StdioServerParameters(
        command="uvx", args=["awslabs.aws-documentation-mcp-server@latest"])),
    prefix="aws_docs",
)
# servidor MCP remoto (ex.: no AgentCore Runtime) com token JWT
remoto = MCPClient(url="https://.../invocations?qualifier=DEFAULT",
                   headers={"Authorization": "Bearer <token>"})

agent = Agent(model=BedrockModel(model_id="us.amazon.nova-2-lite-v1:0"),
              tools=[aws_kb, remoto])
agent("Qual o timeout máximo de uma sessão do AgentCore Browser?")
```

O `Agent` abre e fecha as conexões MCP sozinho (o `MCPClient` é um *tool provider*).
Testado com `strands-agents` 1.69 e `mcp` 2.3 (dez/2026). Dentro do AgentCore Runtime prefira MCPs remotos
(HTTP): o container não tem `uvx` e subprocessos aumentam o cold start.

## Kiro

O Kiro lê `.kiro/settings/mcp.json`. O formato é o mesmo do `.mcp.json`; copie o bloco `mcpServers`.
