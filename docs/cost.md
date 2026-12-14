# Custo: Agente Strands com AgentCore Browser no AgentCore Runtime

Método em [docs/guide/cost-method.md](guide/cost-method.md). Preços de dez/2026, região us-east-1.
Fontes: [AgentCore](https://aws.amazon.com/bedrock/agentcore/pricing/), [Bedrock](https://aws.amazon.com/bedrock/pricing/),
[S3](https://aws.amazon.com/s3/pricing/), [ECR](https://aws.amazon.com/ecr/pricing/).

## Estimativa

| Recurso | Preço unitário | Uso previsto no lab | Total |
|---|---|---|---|
| AgentCore Browser | US$ 0,0895 por vCPU-hora + US$ 0,00945 por GB-hora, cobrado por segundo | ~15 sessões curtas (fases 1 a 4), ~1 min cada | ~US$ 0,07 |
| AgentCore Runtime (agente + MCP) | ARM: US$ 0,1276 por vCPU-hora + US$ 0,0169 por GB-hora, só enquanto processa | ~10 invocações do agente (~1 min cada) + ~5 chamadas MCP | ~US$ 0,05 |
| Amazon Bedrock (Amazon Nova 2 Lite, padrão) | US$ 0,33 por 1M tokens de entrada, US$ 2,75 por 1M de saída | ~8 perguntas (fases 2 e 3) × ~30k entrada + ~2k saída | ~US$ 0,12 |
| Amazon S3 | ~US$ 0,023 por GB-mês | JSONL + gravações, poucos MB, expiram em 30 dias | < US$ 0,01 |
| Amazon ECR | US$ 0,10 por GB-mês | 2 imagens de ~250 MB | ~US$ 0,05/mês |
| CloudWatch Logs | US$ 0,50 por GB ingerido | poucos MB | < US$ 0,01 |
| Cognito, IAM, CloudFormation, AWS Knowledge MCP | grátis neste volume | — | US$ 0 |
| **Total da execução** | | | **~US$ 0,25 (orçado US$ 0,50)** |
| Custo parado (se não apagar) | | S3 + ECR | ~US$ 0,06 / mês |

Os preços do Browser e do Runtime vêm da execução anterior deste estudo (dez/2026); confira na página oficial antes de rodar.
Preço do Nova 2 Lite: Price List API (`AmazonBedrock`, us-east-1, `USE1-Nova2.0Lite-input-tokens` / `-output-tokens`); o perfil
`us.` cobra o preço on-demand regional, e o perfil `global.` sai um pouco mais barato (US$ 0,30 / 2,50).
Para comparar: **Claude Haiku 4.5** custa US$ 1,00 / 5,00 por 1M (~3x a entrada, ~1,8x a saída) e exige assinatura no AWS Marketplace;
com ele a linha do Bedrock da estimativa seria ~US$ 0,32.

## Uso medido (2026-12-13)

Números dos próprios scripts (`usage` do agente, tempos do cliente). O valor faturado vem do Cost Explorer, que leva ~24 h.

| Recurso | Uso medido | Custo calculado |
|---|---|---|
| Amazon Bedrock, Nova 2 Lite | 9 perguntas ao agente (3 locais + 6 no Runtime): **94.767 tokens de entrada, 4.950 de saída** | **US$ 0,045** (com Haiku 4.5 seriam ~US$ 0,12) |
| AgentCore Browser | ~13 sessões (3 da fase 1, 3 da fase 2, 7 da fase 3), ~10 a 30 s cada, todas encerradas | ~US$ 0,02 (limite superior, 2 vCPU + 4 GB o tempo todo) |
| AgentCore Runtime | 6 invocações, ~104 s somados no cliente | < US$ 0,01 |
| S3, ECR, CloudWatch | poucos MB por ~35 min; tudo apagado no teardown | < US$ 0,01 |
| **Total estimado pelo uso** | | **~US$ 0,07** |

Por pergunta (Nova 2 Lite): de US$ 0,0036 (ler uma página) a US$ 0,0093 (crawl + 3 consultas às docs da AWS).

Histórico: **~US$ 0,07** estimados na primeira execução das fases 1 a 3 e **~US$ 0,08** no total estimado depois de
repetir só a fase 3 para os prints. Os US$ 0,08 já incluem os US$ 0,07 e não incluem a fase 4.

## Uso medido (2026-12-14, fase 4)

Recursos no ar de 03:23 a 03:38 UTC (~15 min). Nenhuma chamada ao Bedrock: o modelo da fase 4 é o do cliente (Claude Code).

| Recurso | Uso medido | Custo calculado |
|---|---|---|
| AgentCore Browser | 2 sessões, ~18 s e ~21 s, ambas encerradas | ~US$ 0,002 (limite superior, 2 vCPU + 4 GB o tempo todo) |
| AgentCore Runtime (MCP) | 2 chamadas de `crawl_site` (~30 s e ~36 s) + health checks | < US$ 0,01 |
| ECR, S3, CloudWatch | imagem de ~420 MB por ~11 min, 2 JSONL de 27 KB, ~800 KB de gravações, poucos KB de log | < US$ 0,001 |
| Cost Explorer API | 3 chamadas `GetCostAndUsage` (US$ 0,01 cada) | US$ 0,03 |
| **Total estimado da fase 4** | | **~US$ 0,04** (~US$ 0,01 de uso + US$ 0,03 de consultas) |

O Claude Code informou ~US$ 0,06 de modelo na chamada de teste. Esse valor é da conta Anthropic, não da AWS, e fica fora do total do lab.

## Uso medido (2026-12-14, teste complementar de 10 páginas)

Crawl de 10 páginas em `books.toscrape.com` pelo terminal, com o browser gerenciado `aws.browser.v1` (detalhes em
[results.md](results.md#teste-complementar-da-fase-1-10-páginas-2026-12-14)). Nenhum recurso criado, nenhuma chamada ao
Bedrock e nenhuma consulta ao Cost Explorer.

| Recurso | Uso medido | Custo calculado |
|---|---|---|
| AgentCore Browser | 1 sessão de ~39 s (04:05:05 a 04:05:44 UTC), encerrada; uma execução, sem repetição | ~US$ 0,002 (limite superior, 2 vCPU + 4 GB o tempo todo: US$ 0,0019 + US$ 0,0004) |
| STS e listagem de sessões do browser | chamadas de leitura para conferir conta e encerramento | US$ 0 |
| **Total estimado do teste** | | **~US$ 0,002** |

## Total estimado pelo uso (até 2026-12-14)

| Execução | Estimado |
|---|---|
| Fases 1 a 3 e repetição da fase 3 para os prints (2026-12-13) | ~US$ 0,08 |
| Fase 4: uso na AWS (2026-12-14) | ~US$ 0,01 |
| Fase 4: consultas pagas à API do Cost Explorer (2026-12-14) | US$ 0,03 |
| Teste complementar de 10 páginas (2026-12-14) | ~US$ 0,002 |
| **Total estimado** | **~US$ 0,12** (US$ 0,122 sem arredondar) |

## Custo real

> **Faturamento pendente.** Na conferência pelo console do Cost Explorer em 14/12/2026, os dias 13 e 14
> ainda apareciam como estimados. Bedrock e AgentCore ainda não tinham lançamentos visíveis e o filtro de tags
> não oferecia a tag do lab. O total de US$ 0,00 exibido com duas casas decimais não comprova custo zero.

A tabela registra a consulta à API de 14/12/2026 às 03:39 UTC, anterior ao teste complementar das 04:05 UTC.
Usei a conta de testes do lab, a métrica `UnblendedCost` em USD e granularidade diária. A data final de cada
intervalo é exclusiva.

| Período | Fases cobertas | Filtro | Valor no Cost Explorer | Status |
|---|---|---|---|---|
| 2026-12-13 a 2026-12-14 | 1 a 3 e repetição da 3 | tag `lab=01-agentcore-browser-crawler` | US$ 0,00 | `Estimated`, tag sem dados |
| 2026-12-13 a 2026-12-14 | 1 a 3 e repetição da 3 | conta inteira por `SERVICE` | só Amazon S3: US$ 0,0022; Bedrock, AgentCore e ECR ainda sem lançamento | `Estimated`, parcial |
| 2026-12-14 a 2026-12-15 | 4 | tag, conta por `SERVICE` e Bedrock por `USAGE_TYPE` | US$ 0,00 | `Estimated`, dia ainda em curso |

| Serviço | Valor faturado |
|---|---|
| Amazon Bedrock AgentCore | pendente |
| Amazon Bedrock | pendente |
| Amazon S3 | pendente (US$ 0,0022 estimado em 2026-12-13, conta inteira) |
| Amazon ECR | pendente |
| Amazon CloudWatch | pendente |
| **Total atribuível ao lab** | **pendente** (estimado pelo uso: ~US$ 0,12, já com o teste de 10 páginas) |

Método: tag `lab=01-agentcore-browser-crawler` + filtro por serviço no período para o que não leva a tag (as chamadas
de modelo do Bedrock). Nesta conta membro, `ListCostAllocationTags` é negado ("Linked account doesn't have access to
cost allocation tags"): a ativação das tags `lab` e `project` só pode ser conferida na conta de gerenciamento. Enquanto a
tag não tiver dados, o custo do lab sai por serviço no período, e só vale atribuir ao lab o que não tiver outro uso
na conta nos mesmos dias. O `tools/cost_report.sh` soma `UnblendedCost` por tag e não mostra o `Estimated`;
a soma dele, sozinha, não comprova o faturado.

```bash
./tools/cost_report.sh 01-agentcore-browser-crawler AAAA-MM-DD AAAA-MM-DD
```

## Diferença

Estimativa inicial ~US$ 0,25 (orçado US$ 0,50) contra ~US$ 0,12 estimados pelo uso nas duas datas (~US$ 0,08 das
fases 1 a 3 e repetição, ~US$ 0,04 da fase 4 com as consultas ao Cost Explorer, ~US$ 0,002 do teste de 10 páginas). A diferença vem do modelo: o Nova 2 Lite
usou ~110 mil tokens, bem menos que os ~250 mil previstos. A comparação com o faturado fica para quando o Cost Explorer
consolidar os dois dias.

## Teardown

```bash
./scripts/99_teardown.sh
```

O script encerra sessões abertas do browser, apaga os stacks dos dois Runtimes (agente e MCP), esvazia o bucket, apaga o stack
base (o ECR é esvaziado automaticamente), lista o que sobrou com a tag do lab, apaga os log groups dos Runtimes do lab
e roda `scripts/clean_local.sh` para limpar os artefatos locais.

Verificação de 2026-12-14 depois do teardown da fase 4 (03:39 UTC): o mesmo resultado, nada do lab na conta.

Verificação de 2026-12-13 depois do teardown: nenhum stack `lab01crawler-*`, nenhum Runtime, browser customizado, repositório ECR,
bucket, role ou user pool do lab; 0 log groups `/aws/bedrock-agentcore/runtimes/lab01crawler_*`.

| Item | Removido pelo script? | Custo parado se ficar |
|---|---|---|
| Stack `lab01crawler-agent` (Runtime do agente) | sim | US$ 0 (cobra só por uso) |
| Stack `lab01crawler-runtime` (Runtime MCP) | sim | US$ 0 (cobra só por uso) |
| Stack `lab01crawler-base` (S3, browser, Cognito, ECR, roles) | sim | ~US$ 0,06/mês |
| Sessões abertas do browser | sim | cobra até o timeout (15 min padrão) |
| Log groups `/aws/bedrock-agentcore/runtimes/lab01crawler_*` | sim | centavos |
| Artefatos locais (`output/`, `.last_image*`, `__pycache__`, `*.log`) | sim (`clean_local.sh`) | — |
| Usuário do Cognito | sim (com o user pool) | — |

## Dicas de economia

- Use o `aws.browser.v1` (fase 1) sempre que não precisar de gravação: não cria recurso nenhum.
- Uma sessão por crawl e `client.stop()` no `finally`: sessão esquecida cobra até o timeout.
- Mantenha os limites `MAX_PAGES_LIMIT` e `MAX_DEPTH_LIMIT` baixos.
- Nova 2 Lite como padrão (Haiku só quando a qualidade justificar); limite `max_tokens`.
