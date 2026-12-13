"""Diagrama de arquitetura do lab 01 com os ícones oficiais da AWS.

Gera architecture.png nesta pasta. Rode da raiz do repositório:
  python docs/diagrams/architecture.py
ou ./tools/render_diagrams.sh (renderiza todos os diagramas do lab).
Requer: pip install diagrams  +  Graphviz (apt install graphviz).
"""

from pathlib import Path

from diagrams import Cluster, Diagram, Edge
from diagrams.custom import Custom

HERE = Path(__file__).resolve().parent
ICONS = next(p for p in HERE.parents if (p / "assets" / "aws-icons").is_dir()) / "assets" / "aws-icons"


def icon(label: str, name: str) -> Custom:
    return Custom(label, str(ICONS / f"{name}.png"))


graph_attr = {"fontsize": "20", "pad": "0.4", "splines": "spline", "nodesep": "0.7", "ranksep": "1.0"}

with Diagram("Lab 01 - Agente Strands com AgentCore Browser", filename=str(HERE / "architecture"),
             outformat="png", show=False, direction="LR", graph_attr=graph_attr):
    user = icon("Usuário\nclient/invoke_agent.py", "User")
    dev = icon("Claude Code / Kiro\n(cliente MCP)", "Client")
    sites = icon("Sites alvo", "Internet")
    kb = icon("AWS Knowledge MCP Server\n(remoto, gerenciado pela AWS)", "AWSCloud")

    with Cluster("Conta AWS · us-east-1 · tags project=aws-labs, lab=01-agentcore-browser-crawler"):
        with Cluster("Infra e operação"):
            cfn = icon("CloudFormation\nbase · agent · runtime", "AWSCloudFormation")
            iam = icon("IAM\nRuntimeRole · BrowserRole", "AWSIdentityandAccessManagement")
            ecr = icon("Amazon ECR\nimagens ARM64", "AmazonElasticContainerRegistry")
            cw = icon("CloudWatch\nlogs e métricas", "AmazonCloudWatch")
    
        with Cluster("Amazon Bedrock AgentCore"):
            agent = icon("AgentCore Runtime\nAgente Strands (HTTP)\ncrawler embutido", "AmazonBedrockAgentCore")
            mcp = icon("AgentCore Runtime\nServidor MCP (fase 4)", "AmazonBedrockAgentCore")
            browser = icon("AgentCore Browser\nChrome isolado + gravação", "AmazonBedrockAgentCore")

        bedrock = icon("Amazon Bedrock\nAmazon Nova 2 Lite", "AmazonBedrock")
        cognito = icon("Amazon Cognito\nJWT do MCP", "AmazonCognito")
        s3 = icon("Amazon S3\ncrawls/*.jsonl · recordings/", "AmazonSimpleStorageService")

    user >> Edge(label="InvokeAgentRuntime\n(SigV4)", color="darkgreen", style="bold") >> agent
    agent >> Edge(label="Converse") >> bedrock
    agent >> Edge(label="CDP / WebSocket", color="darkorange", style="bold") >> browser
    agent >> Edge(label="MCP (HTTPS)", style="dashed") >> kb
    browser >> Edge(color="darkorange") >> sites
    browser >> Edge(label="gravação", style="dashed") >> s3
    agent >> Edge(label="JSONL") >> s3

    dev >> Edge(label="MCP + Bearer", style="dashed") >> mcp
    mcp >> Edge(style="dashed", color="darkorange") >> browser
    mcp >> Edge(style="dotted", label="valida token") >> cognito

    ecr >> Edge(style="dotted", label="imagem") >> agent
