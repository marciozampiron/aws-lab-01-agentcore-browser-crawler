#!/usr/bin/env bash
# Custo real de um lab pela tag lab=<id>, agrupado por serviço (Cost Explorer).
# Uso: ./tools/cost_report.sh <lab-id> <inicio AAAA-MM-DD> <fim AAAA-MM-DD, exclusivo>
# Pré-requisito: tag "lab" ativada como cost allocation tag. Cada chamada custa US$ 0,01.
set -euo pipefail
[ $# -eq 3 ] || { echo "Uso: $0 <lab-id> <inicio> <fim>"; exit 1; }
LAB="$1"; START="$2"; END="$3"
aws ce get-cost-and-usage --region us-east-1 \
  --time-period Start="$START",End="$END" --granularity DAILY \
  --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE \
  --filter "{\"Tags\":{\"Key\":\"lab\",\"Values\":[\"$LAB\"]}}" \
  --query "ResultsByTime[].{dia:TimePeriod.Start,itens:Groups[?Metrics.UnblendedCost.Amount!='0'].[Keys[0],Metrics.UnblendedCost.Amount]}" \
  --output json > /tmp/cost_report.json
python3 - "$LAB" /tmp/cost_report.json <<'PY2'
import json, sys
lab, path = sys.argv[1], sys.argv[2]
total = 0.0
for d in json.load(open(path)):
    for svc, amt in d["itens"] or []:
        v = float(amt)
        total += v
        print(f"{d['dia']}  {svc:<45} US$ {v:.4f}")
print(f"\nTotal ({lab}): US$ {total:.4f}")
PY2
