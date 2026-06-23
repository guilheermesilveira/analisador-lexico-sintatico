from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from c_analyzer.lexer import Lexer  # noqa: E402
from c_analyzer.tokens import TokenType  # noqa: E402


class LexerTest(unittest.TestCase):
    def test_tokenizes_keywords_identifiers_literals_and_positions(self) -> None:
        result = Lexer.tokenize_source("int value = 42;\nfloat ratio = 3.14;")

        self.assertTrue(result.ok)
        tokens = [token for token in result.tokens if token.type is not TokenType.EOF]
        self.assertEqual(
            [token.type for token in tokens],
            [
                TokenType.INT,
                TokenType.IDENTIFIER,
                TokenType.EQUAL,
                TokenType.INT_LITERAL,
                TokenType.SEMICOLON,
                TokenType.FLOAT,
                TokenType.IDENTIFIER,
                TokenType.EQUAL,
                TokenType.FLOAT_LITERAL,
                TokenType.SEMICOLON,
            ],
        )
        self.assertEqual((tokens[0].line, tokens[0].column), (1, 1))
        self.assertEqual((tokens[1].line, tokens[1].column), (1, 5))
        self.assertEqual((tokens[5].line, tokens[5].column), (2, 1))

    def test_skips_line_and_block_comments(self) -> None:
        source = "int x; // comentário\n/* bloco */ x += 1;"
        result = Lexer.tokenize_source(source)

        self.assertTrue(result.ok)
        values = [token.value for token in result.tokens if token.type is not TokenType.EOF]
        self.assertEqual(values, ["int", "x", ";", "x", "+=", "1", ";"])

    def test_reports_lexical_errors(self) -> None:
        result = Lexer.tokenize_source("int x = 10 @ 2;\nchar c = 'AB';\n\"aberto")

        self.assertFalse(result.ok)
        messages = [error.message for error in result.errors]
        self.assertTrue(any("Caractere inválido" in message for message in messages))
        self.assertTrue(any("Literal de caractere malformado" in message for message in messages))
        self.assertTrue(any("String não fechada" in message for message in messages))

    def test_reports_unclosed_block_comment(self) -> None:
        result = Lexer.tokenize_source("int x; /* comentário")

        self.assertFalse(result.ok)
        self.assertEqual(result.errors[0].line, 1)
        self.assertIn("Comentário de bloco não fechado", result.errors[0].message)


if __name__ == "__main__":
    unittest.main()
