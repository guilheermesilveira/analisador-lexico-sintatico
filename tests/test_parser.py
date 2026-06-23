from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from c_analyzer.analyzer import analyze_source  # noqa: E402
from c_analyzer.ast_nodes import FunctionDeclaration, Program, VariableDeclaration  # noqa: E402
from c_analyzer.serialization import ast_to_dict  # noqa: E402


class ParserTest(unittest.TestCase):
    def test_parses_global_variables_and_function(self) -> None:
        source = """
        int counter = 1;

        int main(void) {
            int value = counter + 2;
            return value;
        }
        """
        result = analyze_source(source)

        self.assertTrue(result.ok, [str(error) for error in result.errors])
        self.assertIsInstance(result.ast, Program)
        self.assertIsInstance(result.ast.declarations[0], VariableDeclaration)
        self.assertIsInstance(result.ast.declarations[1], FunctionDeclaration)

    def test_parses_control_flow_and_assignments(self) -> None:
        source = """
        int sum_until(int limit) {
            int total = 0;
            for (int i = 0; i < limit; i += 1) {
                if (i % 2 == 0) {
                    total += i;
                } else {
                    total += 1;
                }
            }
            while (total < 100 && limit > 0) {
                total += limit;
                limit -= 1;
            }
            return total;
        }
        """
        result = analyze_source(source)

        self.assertTrue(result.ok, [str(error) for error in result.errors])
        tree = ast_to_dict(result.ast)
        self.assertEqual(tree["declarations"][0]["node_type"], "FunctionDeclaration")
        body_nodes = str(tree["declarations"][0]["body"])
        self.assertIn("ForStatement", body_nodes)
        self.assertIn("IfStatement", body_nodes)
        self.assertIn("WhileStatement", body_nodes)

    def test_parses_arrays_and_function_calls(self) -> None:
        source = """
        int square(int x) {
            return x * x;
        }

        int main(void) {
            int values[3];
            values[0] = square(4);
            return values[0];
        }
        """
        result = analyze_source(source)

        self.assertTrue(result.ok, [str(error) for error in result.errors])
        serialized = str(ast_to_dict(result.ast))
        self.assertIn("ArrayAccessExpression", serialized)
        self.assertIn("CallExpression", serialized)

    def test_reports_missing_semicolon(self) -> None:
        source = """
        int main(void) {
            int value = 10
            return value;
        }
        """
        result = analyze_source(source)

        self.assertFalse(result.ok)
        self.assertIn("';' ao final da declaração", result.errors[0].message)

    def test_reports_unclosed_parenthesis(self) -> None:
        source = """
        int main(void) {
            int value = 10;
            if (value > 0 {
                return value;
            }
        }
        """
        result = analyze_source(source)

        self.assertFalse(result.ok)
        self.assertIn("')' após a condição do if", result.errors[0].message)


if __name__ == "__main__":
    unittest.main()
