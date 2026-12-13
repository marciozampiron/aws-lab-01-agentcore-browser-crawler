#!/usr/bin/env bash
# Gera as imagens dos diagramas a partir das fontes e sincroniza o Mermaid embutido no architecture.md.
#   docs/diagrams/*.py  -> PNG (biblioteca diagrams + ícones oficiais em assets/aws-icons)
#   docs/diagrams/*.mmd -> PNG (Mermaid CLI) + bloco ```mermaid``` em docs/architecture.md
# Por que PNG e não SVG: o SVG do Mermaid CLI usa <foreignObject>, que muitos visualizadores
# (preview do VS Code, vários leitores de Markdown) não desenham. O PNG aparece em qualquer lugar e
# o bloco ```mermaid``` é renderizado nativamente pelo GitHub.
# Uso: ./tools/render_diagrams.sh          (diagramas deste repositório)
# Requisitos: pip install -r requirements-docs.txt ; Graphviz ; Node.js 18+
set -euo pipefail
cd "$(dirname "$0")/.."
command -v dot >/dev/null || { echo "Instale o Graphviz (sudo apt install graphviz)"; exit 1; }
MMDC=(npx -y @mermaid-js/mermaid-cli@11)
TARGETS=("$@"); [ ${#TARGETS[@]} -gt 0 ] || TARGETS=(.)
for LAB in "${TARGETS[@]}"; do
  D="$LAB/docs/diagrams"; [ -d "$D" ] || continue
  echo "== $LAB"
  for PY in "$D"/*.py; do
    [ -e "$PY" ] || continue
    (cd "$D" && python3 "$(basename "$PY")") && echo "   $(basename "$PY") -> png"
  done
  for MMD in "$D"/*.mmd; do
    [ -e "$MMD" ] || continue
    "${MMDC[@]}" -q -i "$MMD" -o "${MMD%.mmd}.png" -b white -s 2
    rm -f "${MMD%.mmd}.svg"
    echo "   $(basename "$MMD") -> png"
  done
  # Copia cada .mmd para o bloco entre <!-- mermaid:NOME ... --> e <!-- /mermaid:NOME --> do architecture.md
  python3 - "$LAB" <<'EOF'
import pathlib, re, sys
lab = pathlib.Path(sys.argv[1]); doc = lab / "docs" / "architecture.md"
if doc.exists():
    s = doc.read_text()
    for mmd in sorted((lab / "docs" / "diagrams").glob("*.mmd")):
        name = mmd.stem
        pat = re.compile(r"(<!-- mermaid:%s\b[^>]*-->\n)```mermaid\n.*?```\n(<!-- /mermaid:%s -->)" % (name, name), re.S)
        src = mmd.read_text().rstrip("\n") + "\n"
        s, n = pat.subn(lambda m: m.group(1) + "```mermaid\n" + src + "```\n" + m.group(2), s)
        if n:
            print(f"   {name}.mmd -> bloco mermaid em docs/architecture.md")
    doc.write_text(s)
EOF
done
