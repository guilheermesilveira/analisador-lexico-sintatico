"""Analisador léxico e sintático simplificado para a linguagem C."""

from c_analyzer.analyzer import AnalysisResult, analyze_file, analyze_source
from c_analyzer.lexer import LexResult, Lexer
from c_analyzer.parser import ParseResult, Parser

__all__ = [
    "AnalysisResult",
    "LexResult",
    "Lexer",
    "ParseResult",
    "Parser",
    "analyze_file",
    "analyze_source",
]
