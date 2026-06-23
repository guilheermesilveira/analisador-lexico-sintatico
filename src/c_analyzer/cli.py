"""Interface de linha de comando do analisador."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from c_analyzer.analyzer import analyze_file
from c_analyzer.dot import ast_to_dot
from c_analyzer.serialization import ast_to_dict, ast_to_json, tokens_to_dict, tokens_to_table


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="c-analyzer",
        description="Analisador léxico e sintático simplificado para programas C.",
    )
    parser.add_argument("source", help="Caminho do arquivo .c a ser analisado.")
    parser.add_argument("--tokens", action="store_true", help="Exibe a lista de tokens.")
    parser.add_argument("--ast", action="store_true", help="Exibe a AST em JSON quando o código for válido.")
    parser.add_argument("--json", action="store_true", help="Exibe o resultado completo em JSON.")
    parser.add_argument("--include-eof", action="store_true", help="Inclui o token EOF na saída.")
    parser.add_argument("--dot", type=Path, help="Salva a AST em formato DOT para uso com Graphviz.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = analyze_file(args.source)

    if args.json:
        payload = {
            "ok": result.ok,
            "tokens": tokens_to_dict(result.tokens, include_eof=args.include_eof),
            "ast": ast_to_dict(result.ast),
            "errors": [error.to_dict() for error in result.errors],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0 if result.ok else 1

    show_tokens = args.tokens or not args.ast
    show_ast = args.ast or not args.tokens

    if show_tokens:
        print("TOKENS")
        print(tokens_to_table(result.tokens, include_eof=args.include_eof))

    if result.errors:
        print("\nERROS")
        for error in result.errors:
            print(f"- {error}")
        return 1

    if show_ast and result.ast is not None:
        print("\nAST")
        print(ast_to_json(result.ast))

    if args.dot and result.ast is not None:
        args.dot.write_text(ast_to_dot(result.ast), encoding="utf-8")
        print(f"\nArquivo DOT gerado em: {args.dot}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
