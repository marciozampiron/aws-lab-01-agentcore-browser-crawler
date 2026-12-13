# Guia para gerar artigos a partir dos labs

Este repositório é a fonte para artigos escritos por outro projeto. Este guia diz onde está cada
informação, para que o artigo saia fiel ao que foi feito.

## Fontes por seção do artigo

| Seção do artigo | Fonte no lab |
|---|---|
| Título, tema, serviços, tags | front matter do `README.md` |
| Problema e motivação | `README.md` > Brief (pergunta, hipótese, por que importa) |
| Aplicações no mundo real | `README.md` > Casos de uso reais |
| Arquitetura | `docs/architecture.md` (diagrama Mermaid + componentes + decisões) |
| Passo a passo | `docs/steps.md` (comandos reais; não inventar comandos) |
| O que aconteceu | `docs/results.md` (números, prints em `docs/img/`, erros) |
| Quanto custou | `docs/cost.md` (estimativa e real; citar a data dos preços) |
| Código de destaque | `agent/agent.py`, `infra/*.yaml`, demais pastas |
| Lições | `docs/results.md` > Conclusões e lições |

## Regras

1. Só escrever artigo de lab com `status: concluido` e `cost_actual_usd` preenchido.
2. Não afirmar nada que não esteja nos arquivos do lab ou nos links oficiais que eles citam.
3. Manter os valores de custo com a data. Se o artigo sair muito depois, avisar que os preços podem ter mudado.
4. Diagramas: reaproveitar o Mermaid do `docs/architecture.md`.
5. Créditos do código: link para a pasta do lab no repositório.

## Estrutura sugerida do artigo

1. Gancho: a pergunta do brief.
2. Contexto: o conceito em 2 ou 3 parágrafos, com links oficiais.
3. Arquitetura: diagrama e uma frase por componente.
4. Mão na massa: fases resumidas, com os trechos de código mais importantes.
5. Resultados: números e o que surpreendeu.
6. Custo: tabela estimativa vs real.
7. Casos de uso: os 5 cenários reais do README, com o que mudaria em cada um.
8. Conclusão: quando usar, quando não usar, próximos passos.
