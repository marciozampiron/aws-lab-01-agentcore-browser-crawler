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

## Custo real

> A preencher com o Cost Explorer depois de ~24 h da execução de 2026-12-13 (`./tools/cost_report.sh 01-agentcore-browser-crawler 2026-12-13 2026-12-14`).

| Serviço | Valor |
|---|---|
| Amazon Bedrock AgentCore | US$ — |
| Amazon Bedrock | US$ — |
| Amazon S3 | US$ — |
| Amazon ECR | US$ — |
| Amazon CloudWatch | US$ — |
| **Total** | **US$ —** |

Método: tag `lab=01-agentcore-browser-crawler` (custos com tag) + filtro por serviço no período para o Bedrock
(as chamadas de modelo não levam a tag do lab). Período: —.

```bash
./tools/cost_report.sh 01-agentcore-browser-crawler AAAA-MM-DD AAAA-MM-DD
```

## Diferença

— (estimativa vs real e por quê)

## Teardown

```bash
./scripts/99_teardown.sh
```

O script encerra sessões abertas do browser, apaga os stacks dos dois Runtimes (agente e MCP), esvazia o bucket, apaga o stack
base (o ECR é esvaziado automaticamente), lista o que sobrou com a tag do lab, apaga os log groups dos Runtimes do lab
e roda `scripts/clean_local.sh` para limpar os artefatos locais.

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
