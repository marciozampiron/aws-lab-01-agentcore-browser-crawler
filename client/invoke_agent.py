"""Chama o agente Strands publicado no AgentCore Runtime (fase 3).

Autenticação IAM (SigV4) com suas credenciais AWS: não precisa de token.
Uso: python client/invoke_agent.py "Leia https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html e resuma em 5 tópicos"
Precisa de AGENT_RUNTIME_ARN (impresso por scripts/03_deploy_agent.sh) ou do stack do agente.
"""
import json
import os
import subprocess
import sys
import uuid

import boto3


def agent_arn() -> str:
    if os.getenv("AGENT_RUNTIME_ARN"):
        return os.environ["AGENT_RUNTIME_ARN"]
    stack = os.getenv("AGENT_STACK", "lab01crawler-agent")
    return subprocess.check_output([
        "aws", "cloudformation", "describe-stacks", "--stack-name", stack,
        "--query", "Stacks[0].Outputs[?OutputKey=='AgentRuntimeArn'].OutputValue",
        "--output", "text"], text=True).strip()


def main(prompt: str) -> None:
    client = boto3.client("bedrock-agentcore", region_name=os.getenv("AWS_REGION", "us-east-1"))
    resp = client.invoke_agent_runtime(
        agentRuntimeArn=agent_arn(),
        runtimeSessionId=str(uuid.uuid4()),  # mínimo 33 caracteres; uuid4 tem 36
        payload=json.dumps({"prompt": prompt}).encode(),
        contentType="application/json",
        accept="application/json",
    )
    body = json.loads(resp["response"].read())
    print(body.get("answer", body))
    print("\n---\n", body.get("usage"))


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "Leia https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html e resuma em 5 tópicos o que o artigo ensina")
