"""CLI: fornecedor-raio-x dossie <CNPJ> [--formato md|json] [opções]."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .dossier import build_dossier
from .report import render_markdown

EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "examples"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fornecedor-raio-x",
        description="Dossiê público de fornecedor a partir de bases abertas, "
                    "sem juízo de valor.")
    sub = parser.add_subparsers(dest="command", required=True)
    dossie = sub.add_parser("dossie", help="monta o dossiê de um CNPJ")
    dossie.add_argument("cnpj", help="CNPJ com ou sem pontuação")
    dossie.add_argument("--formato", choices=["md", "json"], default="md")
    dossie.add_argument("--anos", default=None,
                        help="anos de contratos no PNCP, separados por vírgula")
    dossie.add_argument("--snapshot", type=Path, default=None,
                        help="arquivo JSON local de contratos já coletados")
    dossie.add_argument("--sancoes-csv", type=Path, default=None,
                        help="CSV de download em massa CEIS/CNEP")
    dossie.add_argument("--exemplo", action="store_true",
                        help="usa respostas gravadas em examples/ (sem rede)")
    dossie.add_argument("--sem-cache", action="store_true")
    args = parser.parse_args(argv)

    examples = None
    if args.exemplo:
        examples = json.loads(
            (EXAMPLES_DIR / "respostas-gravadas.json").read_text(encoding="utf-8"))
    years = [int(y) for y in args.anos.split(",")] if args.anos else None
    try:
        dossier = build_dossier(
            args.cnpj, years=years,
            cache_dir=None if args.sem_cache else Path(".cache/fornecedor-raio-x"),
            snapshot=args.snapshot, sanctions_csv=args.sancoes_csv,
            offline_examples=examples)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    if args.formato == "json":
        print(json.dumps(dossier, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(dossier))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
