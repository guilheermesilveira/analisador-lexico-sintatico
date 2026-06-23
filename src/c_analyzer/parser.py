"""Parser recursivo descendente para um subconjunto da linguagem C."""

from __future__ import annotations

from dataclasses import dataclass, field

from c_analyzer.ast_nodes import (
    ArrayAccessExpression,
    AssignmentExpression,
    BinaryExpression,
    Block,
    CallExpression,
    Expression,
    ExpressionStatement,
    ForStatement,
    FunctionDeclaration,
    Identifier,
    IfStatement,
    Literal,
    Parameter,
    Program,
    ReturnStatement,
    Statement,
    UnaryExpression,
    VariableDeclaration,
    VariableDeclarator,
    WhileStatement,
)
from c_analyzer.errors import AnalysisError, ErrorType
from c_analyzer.tokens import Token, TokenType


TYPE_TOKENS = {TokenType.INT, TokenType.FLOAT, TokenType.CHAR, TokenType.VOID}
ASSIGNMENT_TOKENS = {
    TokenType.EQUAL,
    TokenType.PLUS_EQUAL,
    TokenType.MINUS_EQUAL,
    TokenType.STAR_EQUAL,
    TokenType.SLASH_EQUAL,
    TokenType.PERCENT_EQUAL,
}


@dataclass
class ParseResult:
    """Resultado da análise sintática."""

    ast: Program | None = None
    errors: list[AnalysisError] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.ast is not None and not self.errors


class ParseFailure(Exception):
    """Exceção interna para interromper uma produção inválida."""

    def __init__(self, error: AnalysisError) -> None:
        super().__init__(str(error))
        self.error = error


class Parser:
    """Valida a estrutura do programa e constrói a AST."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.current = 0
        self.errors: list[AnalysisError] = []

    @classmethod
    def parse_tokens(cls, tokens: list[Token]) -> ParseResult:
        return cls(tokens).parse()

    def parse(self) -> ParseResult:
        declarations = []

        while not self._is_at_end():
            try:
                declarations.append(self._parse_external_declaration())
            except ParseFailure as failure:
                self.errors.append(failure.error)
                self._synchronize()

        if self.errors:
            return ParseResult(ast=None, errors=self.errors)
        return ParseResult(ast=Program(declarations=declarations), errors=[])

    def _parse_external_declaration(self) -> FunctionDeclaration | VariableDeclaration:
        type_specifier = self._parse_type(allow_void=True)
        name = self._consume(TokenType.IDENTIFIER, "nome de variável ou função")

        if self._match(TokenType.LEFT_PAREN):
            parameters = self._parse_parameters()
            self._consume(TokenType.RIGHT_PAREN, "')' ao final da lista de parâmetros")
            body = self._parse_block()
            return FunctionDeclaration(
                return_type=type_specifier,
                name=name.value,
                parameters=parameters,
                body=body,
            )

        return self._finish_variable_declaration(type_specifier, first_name=name.value)

    def _parse_parameters(self) -> list[Parameter]:
        if self._check(TokenType.RIGHT_PAREN):
            return []
        if self._check(TokenType.VOID) and self._check_next(TokenType.RIGHT_PAREN):
            self._advance()
            return []

        parameters: list[Parameter] = []
        while True:
            type_specifier = self._parse_type(allow_void=False)
            name = self._consume(TokenType.IDENTIFIER, "nome do parâmetro")
            is_array = False
            if self._match(TokenType.LEFT_BRACKET):
                self._consume(TokenType.RIGHT_BRACKET, "']' ao final do parâmetro de vetor")
                is_array = True
            parameters.append(Parameter(type_specifier=type_specifier, name=name.value, is_array=is_array))
            if not self._match(TokenType.COMMA):
                break
        return parameters

    def _parse_statement(self) -> Statement:
        if self._check_any(TYPE_TOKENS):
            return self._parse_variable_declaration()
        if self._match(TokenType.LEFT_BRACE):
            return self._finish_block_after_left_brace()
        if self._match(TokenType.IF):
            return self._parse_if_statement()
        if self._match(TokenType.FOR):
            return self._parse_for_statement()
        if self._match(TokenType.WHILE):
            return self._parse_while_statement()
        if self._match(TokenType.RETURN):
            return self._parse_return_statement()
        return self._parse_expression_statement()

    def _parse_block(self) -> Block:
        self._consume(TokenType.LEFT_BRACE, "'{' para iniciar o bloco")
        return self._finish_block_after_left_brace()

    def _finish_block_after_left_brace(self) -> Block:
        statements: list[Statement] = []
        while not self._check(TokenType.RIGHT_BRACE) and not self._is_at_end():
            try:
                statements.append(self._parse_statement())
            except ParseFailure as failure:
                self.errors.append(failure.error)
                self._synchronize_statement()
        self._consume(TokenType.RIGHT_BRACE, "'}' para fechar o bloco")
        return Block(statements=statements)

    def _parse_variable_declaration(self) -> VariableDeclaration:
        type_specifier = self._parse_type(allow_void=False)
        first_name = self._consume(TokenType.IDENTIFIER, "nome da variável")
        return self._finish_variable_declaration(type_specifier, first_name=first_name.value)

    def _finish_variable_declaration(self, type_specifier: str, first_name: str) -> VariableDeclaration:
        if type_specifier == "void":
            self._raise_error(self._previous(), "Variáveis não podem ser declaradas com tipo void.")

        declarators = [self._parse_declarator_tail(first_name)]
        while self._match(TokenType.COMMA):
            name = self._consume(TokenType.IDENTIFIER, "nome da variável após ','")
            declarators.append(self._parse_declarator_tail(name.value))

        self._consume(TokenType.SEMICOLON, "';' ao final da declaração")
        return VariableDeclaration(type_specifier=type_specifier, declarators=declarators)

    def _parse_declarator_tail(self, name: str) -> VariableDeclarator:
        array_size: Expression | None = None
        initializer: Expression | None = None

        if self._match(TokenType.LEFT_BRACKET):
            if not self._check(TokenType.RIGHT_BRACKET):
                array_size = self._parse_expression()
            self._consume(TokenType.RIGHT_BRACKET, "']' ao final da declaração de vetor")

        if self._match(TokenType.EQUAL):
            initializer = self._parse_expression()

        return VariableDeclarator(name=name, array_size=array_size, initializer=initializer)

    def _parse_if_statement(self) -> IfStatement:
        self._consume(TokenType.LEFT_PAREN, "'(' após if")
        condition = self._parse_expression()
        self._consume(TokenType.RIGHT_PAREN, "')' após a condição do if")
        then_branch = self._parse_statement()
        else_branch = self._parse_statement() if self._match(TokenType.ELSE) else None
        return IfStatement(condition=condition, then_branch=then_branch, else_branch=else_branch)

    def _parse_for_statement(self) -> ForStatement:
        self._consume(TokenType.LEFT_PAREN, "'(' após for")

        initializer: VariableDeclaration | ExpressionStatement | None
        if self._match(TokenType.SEMICOLON):
            initializer = None
        elif self._check_any(TYPE_TOKENS - {TokenType.VOID}):
            initializer = self._parse_variable_declaration()
        else:
            expression = self._parse_expression()
            self._consume(TokenType.SEMICOLON, "';' após a inicialização do for")
            initializer = ExpressionStatement(expression=expression)

        condition = None
        if not self._check(TokenType.SEMICOLON):
            condition = self._parse_expression()
        self._consume(TokenType.SEMICOLON, "';' após a condição do for")

        increment = None
        if not self._check(TokenType.RIGHT_PAREN):
            increment = self._parse_expression()
        self._consume(TokenType.RIGHT_PAREN, "')' após o incremento do for")

        body = self._parse_statement()
        return ForStatement(
            initializer=initializer,
            condition=condition,
            increment=increment,
            body=body,
        )

    def _parse_while_statement(self) -> WhileStatement:
        self._consume(TokenType.LEFT_PAREN, "'(' após while")
        condition = self._parse_expression()
        self._consume(TokenType.RIGHT_PAREN, "')' após a condição do while")
        body = self._parse_statement()
        return WhileStatement(condition=condition, body=body)

    def _parse_return_statement(self) -> ReturnStatement:
        value = None
        if not self._check(TokenType.SEMICOLON):
            value = self._parse_expression()
        self._consume(TokenType.SEMICOLON, "';' após return")
        return ReturnStatement(value=value)

    def _parse_expression_statement(self) -> ExpressionStatement:
        if self._match(TokenType.SEMICOLON):
            return ExpressionStatement(expression=None)
        expression = self._parse_expression()
        self._consume(TokenType.SEMICOLON, "';' ao final da expressão")
        return ExpressionStatement(expression=expression)

    def _parse_expression(self) -> Expression:
        return self._parse_assignment()

    def _parse_assignment(self) -> Expression:
        expression = self._parse_logical_or()

        if self._match_any(ASSIGNMENT_TOKENS):
            operator = self._previous()
            if not isinstance(expression, (Identifier, ArrayAccessExpression)):
                self._raise_error(operator, "Lado esquerdo da atribuição deve ser uma variável ou acesso a vetor.")
            value = self._parse_assignment()
            return AssignmentExpression(target=expression, operator=operator.value, value=value)

        return expression

    def _parse_logical_or(self) -> Expression:
        return self._parse_binary(self._parse_logical_and, {TokenType.OR_OR})

    def _parse_logical_and(self) -> Expression:
        return self._parse_binary(self._parse_equality, {TokenType.AND_AND})

    def _parse_equality(self) -> Expression:
        return self._parse_binary(self._parse_relational, {TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL})

    def _parse_relational(self) -> Expression:
        return self._parse_binary(
            self._parse_additive,
            {TokenType.LESS, TokenType.GREATER, TokenType.LESS_EQUAL, TokenType.GREATER_EQUAL},
        )

    def _parse_additive(self) -> Expression:
        return self._parse_binary(self._parse_multiplicative, {TokenType.PLUS, TokenType.MINUS})

    def _parse_multiplicative(self) -> Expression:
        return self._parse_binary(self._parse_unary, {TokenType.STAR, TokenType.SLASH, TokenType.PERCENT})

    def _parse_unary(self) -> Expression:
        if self._match(TokenType.BANG, TokenType.MINUS, TokenType.PLUS):
            operator = self._previous()
            operand = self._parse_unary()
            return UnaryExpression(operator=operator.value, operand=operand)
        return self._parse_postfix()

    def _parse_postfix(self) -> Expression:
        expression = self._parse_primary()

        while True:
            if self._match(TokenType.LEFT_PAREN):
                arguments = []
                if not self._check(TokenType.RIGHT_PAREN):
                    while True:
                        arguments.append(self._parse_expression())
                        if not self._match(TokenType.COMMA):
                            break
                self._consume(TokenType.RIGHT_PAREN, "')' após os argumentos da chamada")
                expression = CallExpression(callee=expression, arguments=arguments)
                continue

            if self._match(TokenType.LEFT_BRACKET):
                index = self._parse_expression()
                self._consume(TokenType.RIGHT_BRACKET, "']' após o índice do vetor")
                expression = ArrayAccessExpression(array=expression, index=index)
                continue

            return expression

    def _parse_primary(self) -> Expression:
        if self._match(TokenType.INT_LITERAL):
            return Literal(value=self._previous().value, literal_type="int")
        if self._match(TokenType.FLOAT_LITERAL):
            return Literal(value=self._previous().value, literal_type="float")
        if self._match(TokenType.STRING_LITERAL):
            return Literal(value=self._previous().value, literal_type="string")
        if self._match(TokenType.CHAR_LITERAL):
            return Literal(value=self._previous().value, literal_type="char")
        if self._match(TokenType.IDENTIFIER):
            return Identifier(name=self._previous().value)
        if self._match(TokenType.LEFT_PAREN):
            expression = self._parse_expression()
            self._consume(TokenType.RIGHT_PAREN, "')' para fechar expressão agrupada")
            return expression

        self._raise_error(self._peek(), "Expressão esperada.")

    def _parse_binary(self, next_rule, operators: set[TokenType]) -> Expression:
        expression = next_rule()
        while self._match_any(operators):
            operator = self._previous()
            right = next_rule()
            expression = BinaryExpression(left=expression, operator=operator.value, right=right)
        return expression

    def _parse_type(self, *, allow_void: bool) -> str:
        if not self._check_any(TYPE_TOKENS):
            self._raise_error(self._peek(), "Tipo esperado (int, float, char ou void)")
        token = self._advance()
        if token.type is TokenType.VOID and not allow_void:
            self._raise_error(token, "Tipo void não é permitido neste contexto.")
        return token.value

    def _match(self, *token_types: TokenType) -> bool:
        for token_type in token_types:
            if self._check(token_type):
                self._advance()
                return True
        return False

    def _match_any(self, token_types: set[TokenType]) -> bool:
        if self._check_any(token_types):
            self._advance()
            return True
        return False

    def _consume(self, token_type: TokenType, expectation: str) -> Token:
        if self._check(token_type):
            return self._advance()
        found = self._peek()
        self._raise_error(found, f"Esperado {expectation}; encontrado {self._describe_token(found)}.")

    def _check(self, token_type: TokenType) -> bool:
        if self._is_at_end():
            return token_type is TokenType.EOF
        return self._peek().type is token_type

    def _check_next(self, token_type: TokenType) -> bool:
        if self.current + 1 >= len(self.tokens):
            return token_type is TokenType.EOF
        return self.tokens[self.current + 1].type is token_type

    def _check_any(self, token_types: set[TokenType]) -> bool:
        return not self._is_at_end() and self._peek().type in token_types

    def _advance(self) -> Token:
        if not self._is_at_end():
            self.current += 1
        return self._previous()

    def _is_at_end(self) -> bool:
        return self._peek().type is TokenType.EOF

    def _peek(self) -> Token:
        return self.tokens[self.current]

    def _previous(self) -> Token:
        return self.tokens[self.current - 1]

    def _raise_error(self, token: Token, message: str):
        raise ParseFailure(AnalysisError(ErrorType.SYNTAX, token.line, token.column, message))

    def _describe_token(self, token: Token) -> str:
        if token.type is TokenType.EOF:
            return "fim do arquivo"
        return f"{token.value!r} ({token.type.value})"

    def _synchronize(self) -> None:
        if not self._is_at_end():
            self._advance()

        while not self._is_at_end():
            if self._previous().type is TokenType.SEMICOLON:
                return
            if self._peek().type in {
                TokenType.INT,
                TokenType.FLOAT,
                TokenType.CHAR,
                TokenType.VOID,
                TokenType.IF,
                TokenType.FOR,
                TokenType.WHILE,
                TokenType.RETURN,
                TokenType.RIGHT_BRACE,
            }:
                return
            self._advance()

    def _synchronize_statement(self) -> None:
        while not self._is_at_end() and not self._check(TokenType.RIGHT_BRACE):
            if self._previous().type is TokenType.SEMICOLON:
                return
            if self._peek().type in {
                TokenType.INT,
                TokenType.FLOAT,
                TokenType.CHAR,
                TokenType.VOID,
                TokenType.IF,
                TokenType.FOR,
                TokenType.WHILE,
                TokenType.RETURN,
                TokenType.LEFT_BRACE,
            }:
                return
            self._advance()
