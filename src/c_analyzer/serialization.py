"""Serialização de tokens, erros e AST para exibição e testes."""

from __future__ import annotations

import json
from dataclasses import fields, is_dataclass
from enum import Enum
from typing import Any

from c_analyzer.tokens import Token


def ast_to_dict(node: Any) -> Any:
    """Converte recursivamente uma AST em um dicionário serializável."""

    if node is None:
        return None
    if isinstance(node, Enum):
        return node.value
    if isinstance(node, (str, int, float, bool)):
        return node
    if isinstance(node, list):
        return [ast_to_dict(item) for item in node]
    if isinstance(node, tuple):
        return [ast_to_dict(item) for item in node]
    if is_dataclass(node):
        data: dict[str, Any] = {"node_type": type(node).__name__}
        for field_info in fields(node):
            data[field_info.name] = ast_to_dict(getattr(node, field_info.name))
        return data
    return str(node)


def ast_to_json(node: Any, *, indent: int = 2) -> str:
    """Retorna a AST em JSON legível."""

    return json.dumps(ast_to_dict(node), indent=indent, ensure_ascii=False)


def tokens_to_dict(tokens: list[Token], *, include_eof: bool = False) -> list[dict[str, object]]:
    """Converte tokens para dicionários, omitindo EOF por padrão."""

    return [
        token.to_dict()
        for token in tokens
        if include_eof or token.type.value != "EOF"
    ]


def tokens_to_table(tokens: list[Token], *, include_eof: bool = False) -> str:
    """Renderiza tokens em uma tabela ASCII simples, sem dependências externas."""

    visible_tokens = [token for token in tokens if include_eof or token.type.value != "EOF"]
    rows = [["TIPO", "VALOR", "LINHA", "COLUNA"]]
    rows.extend(
        [
            token.type.value,
            token.value.replace("\n", "\\n"),
            str(token.line),
            str(token.column),
        ]
        for token in visible_tokens
    )
    widths = [max(len(row[index]) for row in rows) for index in range(len(rows[0]))]
    rendered_rows = []
    for index, row in enumerate(rows):
        rendered = " | ".join(cell.ljust(widths[column]) for column, cell in enumerate(row))
        rendered_rows.append(rendered)
        if index == 0:
            rendered_rows.append("-+-".join("-" * width for width in widths))
    return "\n".join(rendered_rows)
