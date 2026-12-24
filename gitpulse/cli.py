"""Command-line interface for GitPulse."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import choose_period, demo_commits, filter_commits, read_commits, summarize
from .render import render_report, write_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gitpulse",
        description="Gere um relatório HTML interativo do histórico Git — local, privado e sem dependências.",
        epilog="Exemplo: python -m gitpulse --repo ~/projetos/site --year 2025 --output relatorio.html",
    )
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="caminho do repositório Git (padrão: pasta atual)")
    parser.add_argument("--year", type=int, help="limita a análise a um ano civil, por exemplo 2025")
    parser.add_argument("--author", help="filtra por trecho do nome ou e-mail do autor (sem diferenciar maiúsculas)")
    parser.add_argument("--output", type=Path, default=Path("gitpulse-report.html"), help="arquivo HTML de saída")
    parser.add_argument("--lang", choices=("pt-BR", "en"), default="pt-BR", help="idioma do relatório (padrão: pt-BR)")
    parser.add_argument("--demo", action="store_true", help="usa dados fictícios para experimentar sem um repositório")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.year is not None and not 1 <= args.year <= 9998:
        parser.error("--year deve estar entre 1 e 9998")

    repo = args.repo.expanduser().resolve()
    try:
        source = demo_commits() if args.demo else read_commits(repo)
        period = choose_period(args.year, lang=args.lang)
        selected = filter_commits(source, period, args.author)
        summary = summarize(selected)
        report_name = "Projeto de demonstração" if args.demo and args.lang == "pt-BR" else "Demo project" if args.demo else repo.name or str(repo)
        content = render_report(summary, period, report_name, args.lang, args.author)
        output = args.output.expanduser().resolve()
        write_report(output, content)
    except (OSError, RuntimeError) as exc:
        print(f"gitpulse: erro: {exc}", file=sys.stderr)
        return 2

    print(f"Relatório criado: {output}")
    print(f"{len(selected)} commits · {summary.active_days} dias ativos · período {period.label}")
    return 0
