#!/usr/bin/env bash
# Adiciona ícones oficiais da AWS (AWS Architecture Icons) em assets/aws-icons/ como PNG 256x256.
# Fonte: pacote npm "aws-icons" (SVGs do conjunto oficial). Uso:
#   ./tools/add_aws_icon.sh                       # lista os nomes disponíveis
#   ./tools/add_aws_icon.sh AmazonDynamoDB AWSLambda
set -euo pipefail
cd "$(dirname "$0")/.."
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
(cd "$TMP" && npm pack -s aws-icons@3 >/dev/null && tar xzf aws-icons-*.tgz)
ICONS="$TMP/package/icons"
if [ $# -eq 0 ]; then
  find "$ICONS" -name "*.svg" -printf "%f\n" | sed 's/\.svg$//' | sort | column -c 160; exit 0
fi
for NAME in "$@"; do
  SVG=$(find "$ICONS" -name "$NAME.svg" | head -1)
  [ -n "$SVG" ] || { echo "Não achei $NAME (rode sem argumentos para listar)"; continue; }
  python3 -c "import cairosvg,sys; cairosvg.svg2png(url=sys.argv[1], write_to=sys.argv[2], output_width=256, output_height=256)" \
    "$SVG" "assets/aws-icons/$NAME.png"
  echo "assets/aws-icons/$NAME.png"
done
