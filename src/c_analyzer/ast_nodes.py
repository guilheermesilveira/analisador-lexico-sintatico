"""Nós da Árvore de Sintaxe Abstrata (AST)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


class ASTNode(Protocol):
    """Marcador estrutural para todos os nós da AST."""


@dataclass(frozen=True)
class Program:
    declarations: list[ExternalDeclaration] = field(default_factory=list)


ExternalDeclaration = "FunctionDeclaration | VariableDeclaration"
Statement = (
    "Block | VariableDeclaration | IfStatement | ForStatement | WhileStatement | "
    "ReturnStatement | ExpressionStatement"
)
Expression = (
    "AssignmentExpression | BinaryExpression | UnaryExpression | CallExpression | "
    "ArrayAccessExpression | Identifier | Literal"
)


@dataclass(frozen=True)
class VariableDeclarator:
    name: str
    array_size: Expression | None = None
    initializer: Expression | None = None


@dataclass(frozen=True)
class VariableDeclaration:
    type_specifier: str
    declarators: list[VariableDeclarator]


@dataclass(frozen=True)
class Parameter:
    type_specifier: str
    name: str
    is_array: bool = False


@dataclass(frozen=True)
class FunctionDeclaration:
    return_type: str
    name: str
    parameters: list[Parameter]
    body: Block


@dataclass(frozen=True)
class Block:
    statements: list[Statement] = field(default_factory=list)


@dataclass(frozen=True)
class IfStatement:
    condition: Expression
    then_branch: Statement
    else_branch: Statement | None = None


@dataclass(frozen=True)
class ForStatement:
    initializer: VariableDeclaration | ExpressionStatement | None
    condition: Expression | None
    increment: Expression | None
    body: Statement


@dataclass(frozen=True)
class WhileStatement:
    condition: Expression
    body: Statement


@dataclass(frozen=True)
class ReturnStatement:
    value: Expression | None = None


@dataclass(frozen=True)
class ExpressionStatement:
    expression: Expression | None = None


@dataclass(frozen=True)
class AssignmentExpression:
    target: Expression
    operator: str
    value: Expression


@dataclass(frozen=True)
class BinaryExpression:
    left: Expression
    operator: str
    right: Expression


@dataclass(frozen=True)
class UnaryExpression:
    operator: str
    operand: Expression


@dataclass(frozen=True)
class CallExpression:
    callee: Expression
    arguments: list[Expression]


@dataclass(frozen=True)
class ArrayAccessExpression:
    array: Expression
    index: Expression


@dataclass(frozen=True)
class Identifier:
    name: str


@dataclass(frozen=True)
class Literal:
    value: str
    literal_type: str
