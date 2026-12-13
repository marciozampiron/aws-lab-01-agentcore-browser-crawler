#!/usr/bin/env bash
# Remove os artefatos locais de uma execução: saída do crawler, marcadores de imagem, caches e logs.
# Não mexe no .venv nem em arquivos versionados. Chamado no fim do 99_teardown.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf output
rm -f .last_image .last_image_*
find . -path ./.venv -prune -o -type d -name __pycache__ -print0 | xargs -0 rm -rf
find . -path ./.venv -prune -o -type f -name "*.log" -print0 | xargs -0 rm -f
echo "Artefatos locais removidos (output/, .last_image*, __pycache__, *.log)."
