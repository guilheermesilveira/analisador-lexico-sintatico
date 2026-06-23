"""Modelos de erro compartilhados pelo lexer e pelo parser."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ErrorType(str, Enum):
    """Categorias públicas dos erros reportados pelo analisador."""

    LEXICAL = "lexical"
    SYNTAX = "syntax"


@dataclass(frozen=True)
class AnalysisError:
    """Erro estruturado com posição precisa no código-fonte."""

    error_type: ErrorType
    line: int
    column: int
    message: str

    @property
    def label(self) -> str:
        if self.error_type is ErrorType.LEXICAL:
            return "Erro léxico"
        return "Erro sintático"

    def to_dict(self) -> dict[str, object]:
        return {
            "type": self.error_type.value,
            "line": self.line,
            "column": self.column,
            "message": self.message,
        }

    def __str__(self) -> str:
        return f"{self.label} na linha {self.line}, coluna {self.column}: {self.message}"
