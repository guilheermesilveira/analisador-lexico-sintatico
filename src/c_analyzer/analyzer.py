"""Orquestração das etapas léxica e sintática."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from c_analyzer.ast_nodes import Program
from c_analyzer.errors import AnalysisError
from c_analyzer.lexer import Lexer
from c_analyzer.parser import Parser
from c_analyzer.tokens import Token


@dataclass
class AnalysisResult:
    """Resultado completo da análise de um arquivo ou string."""

    tokens: list[Token] = field(default_factory=list)
    ast: Program | None = None
    errors: list[AnalysisError] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.ast is not None and not self.errors


def analyze_source(source: str) -> AnalysisResult:
    """Executa lexer e parser sobre uma string de código C."""

    lex_result = Lexer.tokenize_source(source)
    errors = list(lex_result.errors)

    if errors:
        return AnalysisResult(tokens=lex_result.tokens, ast=None, errors=errors)

    parse_result = Parser.parse_tokens(lex_result.tokens)
    errors.extend(parse_result.errors)
    return AnalysisResult(tokens=lex_result.tokens, ast=parse_result.ast, errors=errors)


def analyze_file(path: str | Path) -> AnalysisResult:
    """Lê um arquivo e executa a análise completa."""

    source_path = Path(path)
    return analyze_source(source_path.read_text(encoding="utf-8"))
