#!/usr/bin/env python3
"""Valida que este repositório de lab segue as convenções (CONVENTIONS.md).

Uso: python3 tools/check_lab.py
Roda no GitHub Actions a cada push. Sai com código 1 se houver problema. Só usa a biblioteca padrão.

Dois modos:
- lab: o README.md tem o front matter do lab;
- template: existe LAB_README.md (repo aws-labs-template), que é validado no lugar do README.

Também faz uma varredura de dados sensíveis (repositório público): número de conta AWS,
ARNs com conta, chaves de acesso, e-mails e caminhos locais.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = ["docs/architecture.md", "docs/steps.md", "docs/results.md",
                  "docs/cost.md", "scripts/env.sh", "scripts/99_teardown.sh", "scripts/clean_local.sh",
                  "requirements.txt", "agent/app.py", "agent/Dockerfile", "CONVENTIONS.md",
                  # os 4 diagramas obrigatórios: fonte + imagem gerada
                  "docs/diagrams/architecture.py", "docs/diagrams/architecture.png",
                  "docs/diagrams/sequence.mmd", "docs/diagrams/sequence.png",
                  "docs/diagrams/state.mmd", "docs/diagrams/state.png",
                  "docs/diagrams/flowchart.mmd", "docs/diagrams/flowchart.png"]
REQUIRED_KEYS = ["id", "title", "status", "concept", "services", "mcp_servers", "region",
                 "iac", "cost_estimate_usd", "cost_actual_usd", "created", "last_run", "tags"]
STATUS = {"planejado", "em-andamento", "concluido", "arquivado"}
REQUIRED_SECTIONS = {
    "README": ["## Brief", "## Casos de uso reais"],
    # PNG embutido (aparece em qualquer visualizador) + bloco mermaid gerado (o GitHub renderiza)
    "docs/architecture.md": ["diagrams/architecture.png", "diagrams/sequence.png",
                             "diagrams/state.png", "diagrams/flowchart.png",
                             "<!-- mermaid:sequence", "<!-- mermaid:state", "<!-- mermaid:flowchart"],
    "scripts/99_teardown.sh": ["clean_local.sh"],
    "docs/cost.md": ["## Estimativa", "## Custo real", "## Teardown"],
}
FORBIDDEN_FILES = [".labs.env", ".mcp.json", ".env"]
FORBIDDEN_DIRS = [".claude", ".venv", "output"]
SENSITIVE = [
    (r"(?<![\w$.{-])\d{12}(?![\w-])", "número com 12 dígitos (conta AWS?)"),
    (r"arn:aws[\w-]*:[\w-]+:[\w-]*:\d{12}:", "ARN com número de conta"),
    (r"\b(AKIA|ASIA)[A-Z0-9]{16}\b", "chave de acesso AWS"),
    (r"aws_secret_access_key\s*=", "secret key"),
    (r"[\w.+-]+@[\w-]+\.[\w.-]+", "e-mail"),
    (r"/home/[a-z_][\w-]*/|/Users/[A-Za-z][\w-]*/|C:\\\\Users\\\\", "caminho local de usuário"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "chave privada"),
    (r"eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}", "token JWT"),
]
# e-mails que podem aparecer (exemplos genéricos e endereços de serviço)
EMAIL_OK = re.compile(r"noreply@|@example\.(com|org)|@users\.noreply\.github\.com|git@github\.com")
TEXT_EXT = {".md", ".py", ".sh", ".yaml", ".yml", ".json", ".txt", ".mmd", ".example", ".toml", ".cfg", ""}


def front_matter(text: str) -> dict[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    data = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            data[k.strip()] = v.split("#", 1)[0].strip()
    return data


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        files = [ROOT / p for p in out.decode().split("\0") if p]
        if files:
            return files
    except (OSError, subprocess.CalledProcessError):
        pass
    skip = set(FORBIDDEN_DIRS) | {".git", "__pycache__"}
    return [p for p in ROOT.rglob("*") if p.is_file() and not (set(p.relative_to(ROOT).parts) & skip)]


def scan_sensitive(files: list[Path]) -> list[str]:
    errs = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        if p.name in FORBIDDEN_FILES:
            errs.append(f"arquivo local não pode ir para o git: {rel}")
        if set(Path(rel).parts[:-1]) & set(FORBIDDEN_DIRS):
            errs.append(f"pasta local não pode ir para o git: {rel}")
        if p.suffix not in TEXT_EXT or not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for pat, why in SENSITIVE:
                for m in re.finditer(pat, line):
                    if why == "e-mail" and EMAIL_OK.search(m.group(0)):
                        continue
                    errs.append(f"{rel}:{n}: {why}: {m.group(0)[:40]}")
    return errs


def check() -> list[str]:
    errs = []
    template = (ROOT / "LAB_README.md").is_file()
    readme = ROOT / ("LAB_README.md" if template else "README.md")
    for f in REQUIRED_FILES:
        if not (ROOT / f).is_file():
            errs.append(f"falta {f}")
    if not readme.is_file():
        errs.append(f"falta {readme.name}")
        return errs
    body = readme.read_text(encoding="utf-8")
    fm = front_matter(body)
    for k in REQUIRED_KEYS:
        if k not in fm:
            errs.append(f"front matter sem '{k}'")
    if not template:
        lab_id = fm.get("id", "")
        if not re.fullmatch(r"\d{2}-[a-z0-9]+(-[a-z0-9]+)*", lab_id):
            errs.append(f"id '{lab_id}' fora do padrão NN-slug")
        repo = os.environ.get("GITHUB_REPOSITORY", "").split("/")[-1] or ROOT.name
        if repo.startswith("aws-lab-") and repo != f"aws-lab-{lab_id}":
            errs.append(f"repositório '{repo}' deveria se chamar 'aws-lab-{lab_id}'")
        if fm.get("status") and fm["status"] not in STATUS:
            errs.append(f"status inválido '{fm['status']}'")
        if fm.get("status") == "concluido" and fm.get("cost_actual_usd") in (None, "", "null"):
            errs.append("lab concluído sem cost_actual_usd")
    sec = body.split("## Casos de uso reais", 1)[-1].split("\n## ", 1)[0]
    rows = [l for l in sec.splitlines() if re.match(r"^\|\s*\d+\s*\|", l)]
    if "## Casos de uso reais" in body and len(rows) < 5:
        errs.append(f"{readme.name} com {len(rows)} casos de uso (mínimo 5)")
    for f, marks in REQUIRED_SECTIONS.items():
        p = readme if f == "README" else ROOT / f
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            for mark in marks:
                if mark not in text:
                    errs.append(f"{p.name if f == 'README' else f} sem '{mark}'")
    return errs


def main() -> int:
    errs = check()
    sens = scan_sensitive(tracked_files())
    print("Estrutura:", "OK" if not errs else "ERRO")
    for e in errs:
        print(f"  - {e}")
    print("Dados sensíveis:", "OK" if not sens else "ERRO")
    for e in sens:
        print(f"  - {e}")
    return 1 if errs or sens else 0


if __name__ == "__main__":
    sys.exit(main())
