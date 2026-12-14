# Resultados: Agente Strands com AgentCore Browser no AgentCore Runtime

> Execução de 2026-12-13: fases 1, 2 e 3 concluídas com **Amazon Nova 2 Lite**, teardown completo no fim.
> Execução de 2026-12-14: fase 4 (servidor MCP no Runtime) concluída com o cliente Python e com o Claude Code, teardown completo no fim.
> Teste complementar da fase 1 em 2026-12-14 (04:05 UTC): crawl de 10 páginas distintas em `books.toscrape.com`, sem criar recursos.
> Identificadores da conta (IDs, ARNs, nomes de bucket, IDs de sessão) foram omitidos de propósito.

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

#### Teste complementar da fase 1: 10 páginas (2026-12-14)

O critério (1) pede um crawl de 10 páginas pelo terminal, e a fase 1 de 2026-12-13 rodou com `--max-pages 3`.
O blog não serve para esse teste: tem 3 posts publicados, e o `robots.txt` do Blogger bloqueia `/search` (páginas de
marcador). Com profundidade 2, a busca a partir do artigo só alcança 5 páginas permitidas (artigo, home, arquivo de
dez/2026 e os outros 2 posts), e o crawler conta os bloqueios no limite de 10. Por isso o teste complementar usou
outro domínio: o [Books to Scrape](https://books.toscrape.com/), um site de treino feito para praticar scraping.
O `robots.txt` dele responde 404 (nenhuma regra), e o crawler ficou no mesmo domínio, com 1 s de intervalo entre páginas.
Nenhum post foi publicado para criar páginas de teste e nenhum recurso foi criado.

```bash
source .venv/bin/activate
source scripts/env.sh
unset OUTPUT_BUCKET   # salva o JSONL em output/ em vez do S3
URL="https://books.toscrape.com/index.html"
python -m crawler.cli "$URL" --region us-east-1 --browser-id aws.browser.v1 --max-pages 10 --max-depth 2 --delay 1
```

| Campo | Valor |
|---|---|
| Data (UTC) | 2026-12-14, 04:05:03 a 04:05:44 |
| Região / browser | us-east-1, browser gerenciado `aws.browser.v1` |
| Domínio | `books.toscrape.com` (só o mesmo domínio, `robots.txt` respeitado) |
| Duração do comando | 41,0 s, exit 0 |
| Sessão do browser | uma sessão, criada 04:05:05 e `TERMINATED` às 04:05:44 (~39 s); nenhuma sessão aberta depois do teste |
| Páginas / erros | 10 páginas, todas HTTP 200, 0 erros, 0 bloqueios |
| Tentativas | uma execução, sem repetição |
| JSONL | 10 linhas, 63.846 bytes, guardado fora do repositório; SHA-256 `7a6a5577a0e9eecf3c2014f23fedea90cbef74fc6f88a719680bc10f263c77b6` |

| # | Profundidade | Página | Status | Título | `elapsed_ms` |
|---|---|---|---|---|---|
| 1 | 0 | `/index.html` | 200 | All products \| Books to Scrape - Sandbox | 2758 |
| 2 | 1 | `/catalogue/a-light-in-the-attic_1000/index.html` | 200 | A Light in the Attic \| Books to Scrape - Sandbox | 2008 |
| 3 | 1 | `/catalogue/category/books/academic_40/index.html` | 200 | Academic \| Books to Scrape - Sandbox | 1768 |
| 4 | 1 | `/catalogue/category/books/add-a-comment_18/index.html` | 200 | Add a comment \| Books to Scrape - Sandbox | 2010 |
| 5 | 1 | `/catalogue/category/books/adult-fiction_29/index.html` | 200 | Adult Fiction \| Books to Scrape - Sandbox | 1887 |
| 6 | 1 | `/catalogue/category/books/art_25/index.html` | 200 | Art \| Books to Scrape - Sandbox | 1943 |
| 7 | 1 | `/catalogue/category/books/autobiography_27/index.html` | 200 | Autobiography \| Books to Scrape - Sandbox | 1944 |
| 8 | 1 | `/catalogue/category/books/biography_36/index.html` | 200 | Biography \| Books to Scrape - Sandbox | 1860 |
| 9 | 1 | `/catalogue/category/books/business_35/index.html` | 200 | Business \| Books to Scrape - Sandbox | 1979 |
| 10 | 1 | `/catalogue/category/books/childrens_11/index.html` | 200 | Childrens \| Books to Scrape - Sandbox | 1991 |

A página inicial ficou na **profundidade 0**. O crawler seguiu nove links diretos entre os 73 encontrados nela e
coletou as outras **nove páginas na profundidade 1**. Assim, atingiu a meta de dez páginas sem precisar chegar
à profundidade 2 configurada no comando.

Conferi no JSONL que as dez URLs, os títulos e os textos eram distintos, mesmo após normalizar espaços e caixa.
Cada registro tinha `error: null` e de 803 a 2.059 caracteres de texto útil (listas de livros, preços e categorias).
Não houve redirecionamentos, versões móveis duplicadas ou páginas de erro.

As dez navegações somaram 20,1 s e as pausas após cada página, 10 s. Os cerca de 11 s restantes incluíram
a leitura de `robots.txt`, a abertura da sessão, a conexão via CDP, a gravação do JSONL e o encerramento da sessão.
Confirmei o estado `TERMINATED` na lista de sessões do `aws.browser.v1`.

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

Execução de 2026-12-14, us-east-1, conta de testes, mesmas versões de bibliotecas de 2026-12-13 e Claude Code 2.1.332.
A base tinha sido removida no teardown anterior, então rodei `01_deploy_base.sh`, `02_build_push.sh mcp` e
`04_deploy_mcp_runtime.sh`. As fases 1 a 3 não foram repetidas.

| Passo (UTC) | Duração | Resultado |
|---|---|---|
| `01_deploy_base.sh` (03:23 a 03:25) | ~110 s | stack base `CREATE_COMPLETE` |
| `BUILD_NETWORK=host ./scripts/02_build_push.sh mcp` (03:25 a 03:27) | 139 s | imagem ARM64 do servidor MCP no ECR |
| `04_deploy_mcp_runtime.sh` (03:27 a 03:31) | 227 s | Runtime `READY`, protocolo MCP, autenticação JWT do Cognito |
| `source scripts/get_token.sh` | — | usuário de teste no pool do lab, senha aleatória só em memória, token não gravado |
| `99_teardown.sh` (03:34 a 03:38) | 258 s | stacks, bucket, ECR, log group e artefatos locais removidos |

**Teste 1, cliente Python** (`python client/test_remote.py <artigo>`, 03:32:20 a 03:32:50, 30 s, exit 0):
ferramentas listadas `fetch_page` e `crawl_site`; `crawl_site` com `max_pages=3` (profundidade padrão 1) devolveu
`pages: 3`, `errors: 0`, `is_error=False` e o JSONL `crawls/zampaitech.blogspot.com/20261214T033249Z.jsonl` (26.910 bytes).

**Teste 2, Claude Code com o servidor remoto `crawler-aws`** (03:32:50 a 03:33:32; 36 s dentro do Claude Code):
`claude -p` com uma config MCP temporária que tinha só o bloco HTTP `crawler-aws` do `.mcp.json.example`, a URL real do
Runtime e o cabeçalho `Bearer ${BEARER_TOKEN}` literal (a variável só no ambiente do processo), `--strict-mcp-config`,
sem ferramentas nativas (`--tools ""`) e sem WebSearch/WebFetch. O pedido foi usar só `crawl_site` em
`<artigo>` com `max_pages=3`, `max_depth=1` e `same_domain=true`.

- O Claude Code conectou no `crawler-aws` (`connected`) e chamou `mcp__crawler-aws__crawl_site` uma vez, com os parâmetros pedidos.
- A ferramenta devolveu `pages: 3`, `errors: 0` e o JSONL `crawls/zampaitech.blogspot.com/20261214T033325Z.jsonl` (26.910 bytes).
- A resposta listou as 3 páginas, todas HTTP 200, sem erros, com os títulos abaixo. Quem raciocinou foi o modelo do Claude Code; o Nova 2 Lite não participa da fase 4.

| Página | Status | Título | Teste 1 (`elapsed_ms`) | Teste 2 (`elapsed_ms`) |
|---|---|---|---|---|
| artigo do blog (profundidade 0) | 200 | Do formulário ao rollback com Backstage, Jenkins e Kubernetes | 1953 | 2570 |
| home do blog (profundidade 1) | 200 | Zamp | 710 | 903 |
| arquivo de dez/2026 (profundidade 1) | 200 | Zamp | 679 | 640 |

**Como conferi:**
- **S3:** os dois JSONL, um por chamada, com as mesmas 3 URLs, status, títulos, 15 links por página e `error: null`.
- **Sessões do browser:** duas, ambas `TERMINATED`: 03:32:31 a 03:32:49 (teste 1, ~18 s) e 03:33:04 a 03:33:25 (teste 2, ~21 s).
- **CloudWatch:** `Starting browser session`, `Session started` e `Session stopped` nos mesmos horários das duas sessões.
  Fora isso, só `/ping` e `POST /mcp 200` (o servidor roda em modo stateless, então cada mensagem MCP é uma requisição).
- **Gravações:** 5 objetos em `recordings/` (~800 KB) para as duas sessões; apagados com o bucket no teardown.
- Kiro não foi testado nesta execução.

Verificação depois do teardown (03:39 UTC): 0 stacks `lab01crawler-*`, 0 Runtimes, 0 browsers customizados, 0 repositórios
ECR, 0 buckets, 0 user pools, 0 roles e 0 log groups do lab. Localmente, a config temporária do Claude Code foi apagada
e nenhum `.mcp.json` foi criado no repositório.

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
  Na fase 4 (2026-12-14), o mesmo crawler, publicado como servidor MCP no Runtime com JWT do Cognito, foi chamado
  pelo Claude Code e devolveu as 3 páginas do blog sem erro.
- **Quando usar AgentCore Browser:** quando o agente precisa de um navegador real (JS, SPA), isolado, auditável
  (gravação de sessão) e sem manter Chromium em container próprio.
- **Quando não usar:** páginas estáticas simples, onde um `GET` direto resolve mais rápido e mais barato; crawl em larga escala.
- **Lições:**
  1. Em imagem `python:*-slim` ARM64, o Playwright precisa de `libatomic1`. Sem isso o erro só aparece no CloudWatch.
  2. Teste o container localmente (`docker run --platform linux/arm64`) antes do deploy: pega os erros de permissão e de biblioteca em segundos, em vez de 6 minutos de rollback.
  3. Para contas membro de Organization, prefira modelos da Amazon (Nova): nenhuma assinatura de Marketplace envolvida.
  4. O tempo de cada pergunta é dominado pela sessão do browser (~10 s para abrir) e pelo modelo; Runtime vs. local não muda a latência.
  5. No Claude Code, o servidor MCP remoto com JWT funciona com `Bearer ${BEARER_TOKEN}` no `.mcp.json`: o token fica só no ambiente do processo e expira em 60 min, então gere o token logo antes de abrir o cliente.
- **Próximos experimentos:** testar o servidor MCP no Kiro; comparar Nova 2 Lite e Haiku 4.5 na mesma pergunta composta; reaproveitar a sessão do browser entre ferramentas.
