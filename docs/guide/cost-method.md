# Método de custo

Todo lab termina com a seção de custo em `docs/cost.md`, no mesmo formato. Assim os labs podem
ser comparados e qualquer artigo traz o número real, não só a estimativa.

## 1. Antes de rodar: estimativa

1. Liste cada recurso cobrável do lab (o template em `infra/` é a fonte).
2. Para cada um, anote o preço unitário com data e link. Use o MCP `aws-pricing` ou a página oficial de preços.
3. Estime o uso do lab (horas, requisições, GB, tokens) e multiplique.
4. Separe **custo de execução** (enquanto o lab roda) e **custo parado** (o que cobra se ninguém apagar).
5. Preencha `cost_estimate_usd` no front matter do README.

## 2. Durante: registrar uso

- Anote início e fim de cada fase em `docs/results.md` (hora local e UTC).
- Agentes Strands: registre tokens de entrada e saída (`result.metrics.accumulated_usage`); o `agent.py` padrão já imprime.
- Serviços cobrados por tempo de sessão: anote a duração (CloudWatch ou logs do lab).

## 3. Depois: custo real

O custo aparece no Cost Explorer com atraso de até 24 h. Duas formas de medir:

**a) Por tag (preferida).** Ative uma vez as tags `project` e `lab` como
[cost allocation tags](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/activating-tags.html)
(Billing > Cost allocation tags). Só vale para custos gerados depois da ativação.

```bash
./tools/cost_report.sh 01-agentcore-browser-crawler 2026-12-14 2026-12-16
```

**b) Por serviço no período.** Para serviços que não propagam tag para a fatura, filtre por serviço
no dia do lab (Cost Explorer, agrupado por `SERVICE`) e anote que o número inclui qualquer outro uso no período.

Cada chamada da API do Cost Explorer custa US$ 0,01. O console é gratuito.

## 4. Teardown e sobras

1. Rode `scripts/99_teardown.sh`.
2. Confira recursos com a tag do lab:
   `aws resourcegroupstaggingapi get-resources --tag-filters Key=lab,Values=<id>`
3. Anote o que ficou de propósito (ex.: log groups) e quanto custa parado.

## 5. Formato da seção no `docs/cost.md`

| Seção | Conteúdo |
|---|---|
| Estimativa | tabela recurso × preço × uso × total, com data e links |
| Custo real | tabela por serviço vinda do Cost Explorer, método (tag ou serviço), período |
| Diferença | estimativa vs real e por quê |
| Teardown | comando, o que foi removido, o que sobrou e quanto custa parado |
| Dicas de economia | o que faria o lab sair mais barato |
