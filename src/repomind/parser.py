from functools import lru_cache
from pathlib import Path

from tree_sitter import Language, Parser, Node

import tree_sitter_python
import tree_sitter_javascript
import tree_sitter_typescript

from repomind.models import Symbol


# Maps file extensions to their respective grammars.
GRAMMARS = {
    ".py": tree_sitter_python.language,
    ".js": tree_sitter_javascript.language,
    ".jsx": tree_sitter_javascript.language,
    ".ts": tree_sitter_typescript.language_typescript,
    ".tsx": tree_sitter_typescript.language_tsx,
}


FUNCTION_TYPES = {
    "function_definition",
    "function_declaration",
    "generator_function_declaration",
}


CLASS_TYPES = {
    "class_definition",
    "class_declaration",
    "abstract_class_declaration",
}


OTHER_TYPES = {
    "interface_declaration": "interface",
    "type_alias_declaration": "type",
    "enum_declaration": "enum",
}


@lru_cache(maxsize=5)
def get_language(extension: str) -> Language | None:
    """Load and cache a programming language grammar."""

    grammar = GRAMMARS.get(extension)

    if grammar is None:
        return None

    return Language(grammar())


def get_name(node: Node, source: bytes) -> str | None:
    """Extract the name of a syntax tree node."""

    name_node = node.child_by_field_name("name")

    if name_node is None:
        return None

    return source[
        name_node.start_byte:name_node.end_byte
    ].decode("utf-8")


def unwrap_node(node: Node) -> Node:
    """Unwrap decorated Python or exported JS/TS declarations."""

    if node.type == "decorated_definition":

        definition = node.child_by_field_name(
            "definition"
        )

        if definition is not None:
            return definition

    if node.type == "export_statement":

        declaration = node.child_by_field_name(
            "declaration"
        )

        if declaration is not None:
            return declaration

    return node


def create_symbol(
    node: Node,
    name: str,
    kind: str
) -> Symbol:
    """Convert a syntax tree node into source line metadata."""

    start_line = node.start_point.row + 1

    end_line = node.end_point.row + 1

    # Tree-sitter uses an exclusive end position.
    if node.end_point.column == 0:
        end_line -= 1

    return Symbol(
        name=name,
        kind=kind,
        start_line=start_line,
        end_line=max(start_line, end_line)
    )


def extract_symbols(
    file_path: str,
    content: str
) -> list[Symbol]:
    """Extract functions, classes and methods from source code."""

    extension = Path(file_path).suffix.lower()

    language = get_language(extension)

    if language is None:
        return []

    parser = Parser(language)

    source = content.encode("utf-8")

    tree = parser.parse(source)

    # Fall back to text chunking when parsing fails.
    if tree.root_node.has_error:
        return []

    symbols = []

    def visit(
        original_node: Node,
        parent_class: str | None = None
    ):

        node = unwrap_node(original_node)

        name = get_name(node, source)

        # Detect named functions and class methods.
        if (
            node.type in FUNCTION_TYPES
            or node.type == "method_definition"
        ):

            if name:

                full_name = (
                    f"{parent_class}.{name}"
                    if parent_class
                    else name
                )

                kind = (
                    "method"
                    if parent_class
                    else "function"
                )

                symbols.append(
                    create_symbol(
                        original_node,
                        full_name,
                        kind
                    )
                )

            return

        # Detect classes and their methods.
        if node.type in CLASS_TYPES and name:

            full_name = (
                f"{parent_class}.{name}"
                if parent_class
                else name
            )

            symbols.append(
                create_symbol(
                    original_node,
                    full_name,
                    "class"
                )
            )

            body = node.child_by_field_name("body")

            if body is not None:

                for child in body.named_children:
                    visit(child, full_name)

            return

        # Detect TypeScript interfaces, types and enums.
        if node.type in OTHER_TYPES and name:

            symbols.append(
                create_symbol(
                    original_node,
                    name,
                    OTHER_TYPES[node.type]
                )
            )

            return

        # Detect common JavaScript/TypeScript arrow functions.
        if node.type in {
            "lexical_declaration",
            "variable_declaration"
        }:

            declarations = [
                child
                for child in node.named_children
                if child.type == "variable_declarator"
            ]

            if len(declarations) != 1:
                return

            declaration = declarations[0]

            value = declaration.child_by_field_name(
                "value"
            )

            function_name = get_name(
                declaration,
                source
            )

            if (
                function_name
                and value is not None
                and value.type in {
                    "arrow_function",
                    "function_expression"
                }
            ):

                symbols.append(
                    create_symbol(
                        original_node,
                        function_name,
                        "function"
                    )
                )

    # Begin with top-level source code declarations.
    for child in tree.root_node.named_children:
        visit(child)

    return symbols