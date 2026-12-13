"""Entrypoint do agente no Amazon Bedrock AgentCore Runtime.

Contrato do Runtime (protocolo HTTP): POST /invocations e GET /ping na porta 8080.
O BedrockAgentCoreApp cuida disso; só registramos a função de entrada.

Local:  python -m agent.app
        curl -s localhost:8080/invocations -H 'Content-Type: application/json' \
             -d '{"prompt": "Resuma https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html"}'
AWS:    scripts/03_deploy_agent.sh e client/invoke_agent.py
"""

from bedrock_agentcore.runtime import BedrockAgentCoreApp

from agent.crawler_agent import build_agent, usage_report

app = BedrockAgentCoreApp()


@app.entrypoint
async def invoke(payload: dict) -> dict:
    prompt = (payload or {}).get("prompt")
    if not prompt or not isinstance(prompt, str):
        return {"error": "envie {\"prompt\": \"...\"}"}
    agent = build_agent()  # um agente por chamada: sem estado entre requisições
    result = await agent.invoke_async(prompt[:4000])
    return {"answer": str(result), "usage": usage_report(result)}


if __name__ == "__main__":
    app.run()
