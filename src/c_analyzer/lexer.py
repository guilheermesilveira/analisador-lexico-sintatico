"""Analisador léxico para um subconjunto da linguagem C."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from c_analyzer.errors import AnalysisError, ErrorType
from c_analyzer.tokens import KEYWORDS, Token, TokenType


IDENTIFIER_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
FLOAT_RE = re.compile(r"(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+")
INT_RE = re.compile(r"\d+")


MULTI_CHAR_TOKENS: dict[str, TokenType] = {
    "==": TokenType.EQUAL_EQUAL,
    "!=": TokenType.BANG_EQUAL,
    "<=": TokenType.LESS_EQUAL,
    ">=": TokenType.GREATER_EQUAL,
    "&&": TokenType.AND_AND,
    "||": TokenType.OR_OR,
    "+=": TokenType.PLUS_EQUAL,
    "-=": TokenType.MINUS_EQUAL,
    "*=": TokenType.STAR_EQUAL,
    "/=": TokenType.SLASH_EQUAL,
    "%=": TokenType.PERCENT_EQUAL,
}


SINGLE_CHAR_TOKENS: dict[str, TokenType] = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.PERCENT,
    "<": TokenType.LESS,
    ">": TokenType.GREATER,
    "!": TokenType.BANG,
    "=": TokenType.EQUAL,
    "(": TokenType.LEFT_PAREN,
    ")": TokenType.RIGHT_PAREN,
    "{": TokenType.LEFT_BRACE,
    "}": TokenType.RIGHT_BRACE,
    "[": TokenType.LEFT_BRACKET,
    "]": TokenType.RIGHT_BRACKET,
    ",": TokenType.COMMA,
    ";": TokenType.SEMICOLON,
}


TOKEN_BREAKERS = set(" \t\r\n(){}[];,\"'") | set("+-*/%<>=!&|")


@dataclass
class LexResult:
    """Resultado da análise léxica."""

    tokens: list[Token] = field(default_factory=list)
    errors: list[AnalysisError] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


class Lexer:
    """Tokeniza programas C simples preservando linha e coluna."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.index = 0
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []
        self.errors: list[AnalysisError] = []

    @classmethod
    def tokenize_source(cls, source: str) -> LexResult:
        return cls(source).tokenize()

    def tokenize(self) -> LexResult:
        while not self._is_at_end():
            char = self._peek()

            if char in " \t\r":
                self._advance()
                continue
            if char == "\n":
                self._advance()
                continue
            if char == "/" and self._peek(1) == "/":
                self._skip_line_comment()
                continue
            if char == "/" and self._peek(1) == "*":
                self._skip_block_comment()
                continue
            if char == '"':
                self._consume_string()
                continue
            if char == "'":
                self._consume_char()
                continue
            if char.isalpha() or char == "_":
                self._consume_identifier_or_keyword()
                continue
            if char.isdigit() or (char == "." and self._peek(1).isdigit()):
                self._consume_number()
                continue

            if self._consume_operator_or_delimiter():
                continue

            self._add_error(f"Caractere inválido: {char!r}", self.line, self.column)
            self._advance()

        self.tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return LexResult(tokens=self.tokens, errors=self.errors)

    def _consume_identifier_or_keyword(self) -> None:
        line, column = self.line, self.column
        match = IDENTIFIER_RE.match(self.source, self.index)
        if match is None:
            self._add_error("Identificador malformado.", line, column)
            self._advance()
            return
        value = match.group(0)
        self._advance_many(value)
        self.tokens.append(Token(KEYWORDS.get(value, TokenType.IDENTIFIER), value, line, column))

    def _consume_number(self) -> None:
        line, column = self.line, self.column
        float_match = FLOAT_RE.match(self.source, self.index)
        int_match = INT_RE.match(self.source, self.index)

        if float_match is not None:
            value = float_match.group(0)
            token_type = TokenType.FLOAT_LITERAL
        elif int_match is not None:
            value = int_match.group(0)
            token_type = TokenType.INT_LITERAL
        else:
            value = self._consume_until_breaker()
            self._add_error(f"Literal numérico malformado: {value!r}", line, column)
            return

        end_index = self.index + len(value)
        next_char = self.source[end_index] if end_index < len(self.source) else ""
        if next_char and (next_char.isalpha() or next_char == "_" or next_char == "."):
            malformed = value + self._consume_suffix_from(end_index)
            self.index = end_index
            self._set_position_from_consumed(value)
            remaining = malformed[len(value) :]
            self._advance_many(remaining)
            self._add_error(f"Literal numérico malformado: {malformed!r}", line, column)
            return

        self._advance_many(value)
        self.tokens.append(Token(token_type, value, line, column))

    def _consume_string(self) -> None:
        start_line, start_column = self.line, self.column
        lexeme = self._advance()

        while not self._is_at_end():
            char = self._peek()
            if char == '"':
                lexeme += self._advance()
                self.tokens.append(Token(TokenType.STRING_LITERAL, lexeme, start_line, start_column))
                return
            if char == "\n":
                self._add_error("String não fechada antes do fim da linha.", start_line, start_column)
                return
            if char == "\\":
                lexeme += self._advance()
                if self._is_at_end():
                    break
                lexeme += self._advance()
                continue
            lexeme += self._advance()

        self._add_error("String não fechada antes do fim do arquivo.", start_line, start_column)

    def _consume_char(self) -> None:
        start_line, start_column = self.line, self.column
        lexeme = self._advance()
        content = ""

        while not self._is_at_end():
            char = self._peek()
            if char == "'":
                lexeme += self._advance()
                if self._is_valid_char_content(content):
                    self.tokens.append(Token(TokenType.CHAR_LITERAL, lexeme, start_line, start_column))
                else:
                    self._add_error(f"Literal de caractere malformado: {lexeme!r}", start_line, start_column)
                return
            if char == "\n":
                self._add_error("Literal de caractere não fechado antes do fim da linha.", start_line, start_column)
                return
            if char == "\\":
                lexeme += self._advance()
                if self._is_at_end():
                    break
                escaped = self._advance()
                lexeme += escaped
                content += "\\" + escaped
                continue
            consumed = self._advance()
            lexeme += consumed
            content += consumed

        self._add_error("Literal de caractere não fechado antes do fim do arquivo.", start_line, start_column)

    def _consume_operator_or_delimiter(self) -> bool:
        line, column = self.line, self.column
        two_chars = self._peek() + self._peek(1)
        token_type = MULTI_CHAR_TOKENS.get(two_chars)
        if token_type is not None:
            self._advance_many(two_chars)
            self.tokens.append(Token(token_type, two_chars, line, column))
            return True

        char = self._peek()
        token_type = SINGLE_CHAR_TOKENS.get(char)
        if token_type is not None:
            self._advance()
            self.tokens.append(Token(token_type, char, line, column))
            return True

        if char in {"&", "|"}:
            self._add_error(f"Operador incompleto ou inválido: {char!r}", line, column)
            self._advance()
            return True

        return False

    def _skip_line_comment(self) -> None:
        while not self._is_at_end() and self._peek() != "\n":
            self._advance()

    def _skip_block_comment(self) -> None:
        start_line, start_column = self.line, self.column
        self._advance_many("/*")
        while not self._is_at_end():
            if self._peek() == "*" and self._peek(1) == "/":
                self._advance_many("*/")
                return
            self._advance()
        self._add_error("Comentário de bloco não fechado.", start_line, start_column)

    def _consume_suffix_from(self, start_index: int) -> str:
        suffix = ""
        index = start_index
        while index < len(self.source) and self.source[index] not in TOKEN_BREAKERS:
            suffix += self.source[index]
            index += 1
        if index < len(self.source) and self.source[index] == ".":
            suffix += self.source[index]
            index += 1
            while index < len(self.source) and self.source[index] not in TOKEN_BREAKERS:
                suffix += self.source[index]
                index += 1
        return suffix

    def _consume_until_breaker(self) -> str:
        line_start = self.index
        while not self._is_at_end() and self._peek() not in TOKEN_BREAKERS:
            self._advance()
        return self.source[line_start : self.index]

    def _is_valid_char_content(self, content: str) -> bool:
        if not content:
            return False
        if len(content) == 1:
            return True
        return len(content) == 2 and content.startswith("\\")

    def _advance_many(self, value: str) -> None:
        for _ in value:
            self._advance()

    def _advance(self) -> str:
        char = self.source[self.index]
        self.index += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def _peek(self, offset: int = 0) -> str:
        target = self.index + offset
        if target >= len(self.source):
            return ""
        return self.source[target]

    def _is_at_end(self) -> bool:
        return self.index >= len(self.source)

    def _set_position_from_consumed(self, consumed: str) -> None:
        for char in consumed:
            if char == "\n":
                self.line += 1
                self.column = 1
            else:
                self.column += 1

    def _add_error(self, message: str, line: int, column: int) -> None:
        self.errors.append(AnalysisError(ErrorType.LEXICAL, line, column, message))
