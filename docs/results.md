# Resultados: Agente Strands com AgentCore Browser no AgentCore Runtime

> Execução de 2026-12-13: fases 1, 2 e 3 concluídas com **Amazon Nova 2 Lite**. A fase 4 (servidor MCP no Runtime)
> ficou para depois. Teardown completo no fim. Identificadores da conta (IDs, ARNs, nomes de bucket) foram omitidos de propósito.

## Execução

| Campo | Valor |
|---|---|
| Data | 2026-12-13 |
| Região | us-east-1 |
| Versões | strands-agents 1.69.0, bedrock-agentcore 1.30.0, playwright 1.66.0, mcp 2.3.0, boto3 1.44.23, Python 3.12.3 |
| Modelo do agente | `us.amazon.nova-2-lite-v1:0` (Amazon Nova 2 Lite). O Claude Haiku 4.5 foi bloqueado pelo Marketplace (ver Problemas) |
| Preço usado no `usage` | US$ 0,33 por 1M tokens de entrada, US$ 2,75 por 1M de saída (Price List API, us-east-1, on-demand) |
| Site de teste | [Do formulário ao rollback com Backstage, Jenkins e Kubernetes](https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html) (blog do autor do lab) |
| Duração total | ~1 h 10 min, incluindo diagnósticos; os recursos da fase 3 ficaram no ar ~35 min |

## Por fase

### Fase 1 — Crawler pelo terminal
- Comando: `python -m crawler.cli https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html --max-pages 3 --max-depth 1` (browser gerenciado `aws.browser.v1`, nenhum recurso criado)
- Páginas / erros: 3 páginas, todas HTTP 200, 0 erros (o artigo, a home do blog e o arquivo de dez/2026; 15 links cada)
- Tempo por página (`elapsed_ms`): 3615 ms (primeira, com a sessão "fria"), 1988 ms e 1857 ms
- Tempo total do comando: ~20,1 s (criar sessão, conectar via CDP, 3 páginas com 1 s de delay, salvar o JSONL, fechar a sessão)
- Saída: `output/crawls/zampaitech.blogspot.com/<timestamp>.jsonl` (local; apagado pelo `clean_local.sh`)

### Fase 2 — Agente Strands local

Ferramentas carregadas: `fetch_page`, `crawl_site` e 5 do AWS Knowledge MCP (`aws_kb_aws___search_documentation`,
`read_documentation`, `get_regional_availability`, `list_regions`, `retrieve_skill`).

| Pergunta | Ferramentas chamadas | Tokens entrada / saída | Ciclos | Custo do modelo | Tempo |
|---|---|---|---|---|---|
| "Leia https://aws.amazon.com/bedrock/agentcore/ e explique em 5 tópicos o que é o AgentCore" | `fetch_page` 1x | 8.103 / 387 | 2 | US$ 0,0037 | ~30,2 s |
| Crawl de 3 páginas + regiões do AgentCore Browser via docs AWS (teste das outras ferramentas) | `crawl_site` 1x, `aws_kb_..._search_documentation` 2x, `aws_kb_..._get_regional_availability` 1x | 25.948 / 272 | 5 | US$ 0,0093 | ~33,1 s |
| **Blog:** "Leia <artigo> e resuma em 5 tópicos o que o artigo ensina" | `fetch_page` 1x | 8.764 / 1.152 | 2 | US$ 0,0061 | ~23,6 s |

- Todas as chamadas de ferramenta terminaram sem erro.
- Qualidade: o resumo do blog saiu correto e bem estruturado (autosserviço via Backstage, Jenkins como código com
  filtro por tópico `golden-path`, esteira padrão com Makefile e scans `gitleaks`/`trivy`, deploy com Kustomize,
  operações pelo Backstage). Com o pedido composto (crawl + regiões), o Nova 2 Lite respondeu só a segunda parte:
  ele segue pior que o Haiku pedidos com várias etapas.

### Fase 3 — Agente Strands no AgentCore Runtime
- Tempo de deploy: base **103 s**; build/push da imagem ARM64 em x86 com emulação **123 a 149 s**; stack do agente **225 s** (criação e atualização)
- Teardown: **256 s** (stacks, bucket, ECR) + log groups apagados

Invocações com `python client/invoke_agent.py` (após as duas correções da tabela de problemas):

| Pergunta | Ferramentas (pelo `usage`/resposta) | Tokens entrada / saída | Custo do modelo | Tempo cliente |
|---|---|---|---|---|
| **Blog:** "Leia <artigo> e resuma em 5 tópicos o que o artigo ensina" (1ª chamada após o deploy) | `fetch_page` | 8.764 / 1.068 | US$ 0,0058 | 23,7 s |
| "Leia https://aws.amazon.com/bedrock/agentcore/pricing/ e explique como o Browser é cobrado" | `fetch_page` | 8.779 / 405 | US$ 0,0040 | 17,9 s |
| "Faça crawl de <artigo> com até 3 páginas e liste os títulos encontrados" | `crawl_site` | 7.632 / 404 | US$ 0,0036 | 27,2 s |

- **Local vs. nuvem (mesma pergunta do blog):** 23,6 s local e 23,7 s no Runtime; tokens de entrada iguais (8.764),
  saída 1.152 vs 1.068; custo do modelo US$ 0,0061 vs US$ 0,0058. Rodar no Runtime não acrescentou latência perceptível:
  o tempo é dominado pela sessão do browser e pelo modelo.
- **Cold start:** não deu para isolar com precisão. A primeira chamada após um deploy novo (que falhou rápido no
  browser, ver Problemas) levou 10,0 s contra 7,6 s de uma chamada parecida depois, ou seja, alguns segundos no máximo.
- **JSONL no S3:** sim, `s3://<BUCKET>/crawls/zampaitech.blogspot.com/<timestamp>.jsonl` (~27 KB) gravado pelo `crawl_site`.
- **Gravação das sessões:** o browser customizado gravou 3 sessões em `s3://<BUCKET>/recordings/` (130 a 400 KB cada).
- **Logs:** grupo `/aws/bedrock-agentcore/runtimes/lab01crawler_agent-<ID>-DEFAULT` no CloudWatch; foi por ele que achamos o erro do `libatomic`.
- Sessões do browser: 7 abertas no total na fase 3, todas `TERMINATED` no fim (nenhuma esquecida).

### Prints do console (fase 3)

Capturados numa segunda execução da fase 3 em 2026-12-13 (mesmo código, mesmas duas perguntas: resumo do blog em 21 s e
crawl de 3 páginas em 26 s). Conta, usuário, ARNs, bucket e IDs foram ocultados antes da captura.

**Runtime do agente publicado no AgentCore** (status Active, tipo Runtime):

![Lista de agentes no AgentCore com o lab01crawler_agent](img/fase-3-runtime-lista.png)

**Configuração do Runtime**: microVM, ARM64, capacidade por consumo, versão 1 no endpoint DEFAULT:

![Configuração do Runtime do agente](img/fase-3-runtime-configuracao.png)

**AgentCore Browser**: o browser customizado do lab (com gravação) ao lado do `aws.browser.v1` gerenciado:

![Lista de browsers no AgentCore](img/fase-3-browser-lista.png)

**Sessões do browser criadas pelo agente**, já `Terminated` (o crawler fecha a sessão no fim), com link para a gravação:

![Sessões do browser customizado](img/fase-3-browser-sessoes.png)

**Replay da sessão do crawl**: o AgentCore Browser navegando no blog, com as 3 páginas visitadas e a aba de CDP:

![Replay da sessão do crawl do blog](img/fase-3-replay-sessao.png)

**Logs do Runtime no CloudWatch** (`/aws/bedrock-agentcore/runtimes/lab01crawler_agent-<ID>-DEFAULT`):

![Log events do Runtime no CloudWatch](img/fase-3-cloudwatch-logs.png)

**Saída do crawl no S3**: o JSONL gravado pelo `crawl_site` em `crawls/zampaitech.blogspot.com/`:

![JSONL do crawl no bucket S3](img/fase-3-s3-crawls.png)

**Stacks do CloudFormation** antes do teardown (a descrição aparece com `??` no lugar dos acentos porque o
`aws cloudformation deploy` enviou o template sem UTF-8; é só cosmético):

![Stacks lab01crawler-base e lab01crawler-agent em CREATE_COMPLETE](img/fase-3-cloudformation-stacks.png)

### Fase 4 — Servidor MCP no AgentCore Runtime
- Não executada nesta rodada (fica para a próxima). As correções de Dockerfile abaixo já foram aplicadas também em `mcp_server/Dockerfile`.

## Problemas encontrados

| Problema | Causa | Solução |
|---|---|---|
| Bedrock `Converse` negado com `AccessDeniedException` ("account is currently being verified") | Conta AWS nova ainda em verificação: a AWS bloqueia algumas APIs até terminar (normalmente < 2 h) | Esperar a verificação. Não é IAM nem acesso ao modelo |
| Claude Haiku 4.5: `ConverseStream` negado com `INVALID_PAYMENT_INSTRUMENT` ("Your AWS Marketplace subscription for this model cannot be completed"), embora um `Converse` mínimo tenha funcionado logo antes | Modelos da Anthropic no Bedrock dependem de uma assinatura no AWS Marketplace, que exige forma de pagamento válida na conta pagadora. A conta é membro de uma AWS Organization (pagamento na management account; a conta membro não consegue ver as SCPs) | Trocar o modelo padrão para **Amazon Nova 2 Lite**, que não depende do Marketplace. Haiku fica como opção via `MODEL_ID` |
| Playwright falhou no `connect_over_cdp` com `getaddrinfo ENOTFOUND bedrock-agentcore.<região>.amazonaws.com` | O ambiente de execução tinha saída só por proxy HTTP: o boto3 usa o proxy, o WebSocket do driver Node do Playwright não | Rodar o crawler com acesso direto à internet. Problema do ambiente, não do código |
| Docker `permission denied` no `/var/run/docker.sock` | O sandbox de execução tirava o processo do grupo `docker` | Rodar o build com o usuário normal (que está no grupo `docker`) |
| `pip install` dentro do `docker buildx build` falhou com "Temporary failure in name resolution" | DNS da rede bridge do Docker no build ARM64 emulado (host com `systemd-resolved` em 127.0.0.53) | Nova opção `BUILD_NETWORK=host ./scripts/02_build_push.sh agent` |
| Stack do agente: `CREATE_FAILED` "The runtime process exited unexpectedly" | Os arquivos do repositório tinham permissão 600; o `COPY` manteve isso e o container roda como usuário `app`, que não conseguia ler `/app/agent/__init__.py` (`PermissionError`) | `RUN chmod -R a+rX /app` antes do `USER app` nos Dockerfiles (agente, MCP e template). Stack apagado e recriado |
| No Runtime, `fetch_page`/`crawl_site` falhavam com "connection closed while reading" e o agente respondia sem ler a página | O driver Node do Playwright (ARM64) não carregava: `libatomic.so.1: cannot open shared object file` (visto no CloudWatch). A resposta sobre preços saiu certa só porque o agente caiu nas ferramentas `aws_kb_*` | `apt-get install libatomic1` nos Dockerfiles do agente e do MCP; rebuild e update do stack |
| A API de tags ainda listava o user pool do Cognito logo depois do teardown | Atraso de indexação da Resource Groups Tagging API | Conferido direto no Cognito: o pool não existe mais |

## Conclusões e lições

- **A hipótese se confirmou?** Sim para as fases 1 a 3: o agente no AgentCore Runtime leu páginas reais pelo
  AgentCore Browser, gravou o crawl no S3 e respondeu com fontes, pagando só pelo uso (~US$ 0,05 de modelo no lab inteiro).
  A fase 4 (MCP para Claude Code) ainda falta.
- **Quando usar AgentCore Browser:** quando o agente precisa de um navegador real (JS, SPA), isolado, auditável
  (gravação de sessão) e sem manter Chromium em container próprio.
- **Quando não usar:** páginas estáticas simples, onde um `GET` direto resolve mais rápido e mais barato; crawl em larga escala.
- **Lições:**
  1. Em imagem `python:*-slim` ARM64, o Playwright precisa de `libatomic1`. Sem isso o erro só aparece no CloudWatch.
  2. Teste o container localmente (`docker run --platform linux/arm64`) antes do deploy: pega os erros de permissão e de biblioteca em segundos, em vez de 6 minutos de rollback.
  3. Para contas membro de Organization, prefira modelos da Amazon (Nova): nenhuma assinatura de Marketplace envolvida.
  4. O tempo de cada pergunta é dominado pela sessão do browser (~10 s para abrir) e pelo modelo; Runtime vs. local não muda a latência.
- **Próximos experimentos:** fase 4 (servidor MCP no Runtime + Claude Code); comparar Nova 2 Lite e Haiku 4.5 na mesma pergunta composta; reaproveitar a sessão do browser entre ferramentas.
