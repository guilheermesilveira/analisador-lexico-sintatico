"""Exportação simples da AST para o formato DOT do Graphviz."""

from __future__ import annotations

from dataclasses import fields, is_dataclass
from typing import Any


def ast_to_dot(ast: Any) -> str:
    """Gera um grafo DOT da AST sem depender do pacote graphviz."""

    lines = [
        "digraph AST {",
        "  graph [rankdir=TB];",
        '  node [shape=box, style="rounded,filled", fillcolor="#f8fafc", color="#334155"];',
        '  edge [color="#64748b"];',
    ]
    counter = 0

    def next_id() -> str:
        nonlocal counter
        counter += 1
        return f"node_{counter}"

    def escape(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')

    def visit(value: Any, edge_label: str | None = None, parent_id: str | None = None) -> str:
        node_id = next_id()

        if is_dataclass(value):
            primitive_lines = []
            child_fields = []
            for field_info in fields(value):
                field_value = getattr(value, field_info.name)
                if is_dataclass(field_value) or isinstance(field_value, list):
                    child_fields.append((field_info.name, field_value))
                else:
                    primitive_lines.append(f"{field_info.name}: {field_value!r}")
            label_parts = [type(value).__name__, *primitive_lines]
            label = "\\n".join(escape(part) for part in label_parts)
            lines.append(f'  {node_id} [label="{label}"];')
            if parent_id is not None:
                edge = f' [label="{escape(edge_label or "")}"]' if edge_label else ""
                lines.append(f"  {parent_id} -> {node_id}{edge};")
            for field_name, child_value in child_fields:
                if isinstance(child_value, list):
                    for index, item in enumerate(child_value):
                        visit(item, f"{field_name}[{index}]", node_id)
                elif child_value is not None:
                    visit(child_value, field_name, node_id)
            return node_id

        label = escape(repr(value))
        lines.append(f'  {node_id} [label="{label}"];')
        if parent_id is not None:
            edge = f' [label="{escape(edge_label or "")}"]' if edge_label else ""
            lines.append(f"  {parent_id} -> {node_id}{edge};")
        return node_id

    visit(ast)
    lines.append("}")
    return "\n".join(lines)
