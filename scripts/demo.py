"""Executa uma demonstração com os exemplos válidos e inválidos."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from c_analyzer import analyze_file  # noqa: E402
from c_analyzer.serialization import ast_to_json, tokens_to_table  # noqa: E402


def main() -> int:
    examples = sorted((ROOT / "examples").glob("*/*.c"))
    for path in examples:
        print("=" * 80)
        print(path.relative_to(ROOT))
        result = analyze_file(path)
        print("\nTOKENS")
        print(tokens_to_table(result.tokens))
        if result.errors:
            print("\nERROS")
            for error in result.errors:
                print(f"- {error}")
        else:
            print("\nAST")
            print(ast_to_json(result.ast))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
