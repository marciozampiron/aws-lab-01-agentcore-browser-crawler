# AgentCore Runtime usa ARM64 por padrão
FROM --platform=linux/arm64 python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
# O driver Node do Playwright precisa de libatomic1 na imagem slim (arm64)
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
# Só o pacote Python do Playwright: o navegador é o AgentCore Browser (remoto),
# então não precisamos de "playwright install chromium" aqui.
RUN pip install --no-cache-dir -r requirements.txt
COPY crawler/ crawler/
COPY mcp_server/ mcp_server/
# Garante leitura pelo usuário app mesmo se o checkout tiver arquivos 600
RUN chmod -R a+rX /app && useradd -m app
USER app
EXPOSE 8000
CMD ["python", "mcp_server/server.py"]
