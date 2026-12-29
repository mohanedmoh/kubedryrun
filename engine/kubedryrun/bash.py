"""Reads Bash scripts without running them."""

import re
from collections.abc import Iterator

import tree_sitter
import tree_sitter_bash
from tree_sitter import Node

PARSER = tree_sitter.Parser(tree_sitter.Language(tree_sitter_bash.language()))


def parse(text: str) -> Node:
    return PARSER.parse(text.encode()).root_node


def walk(node: Node) -> Iterator[Node]:
    yield node
    for child in node.children:
        yield from walk(child)


def line(node: Node) -> int:
    return node.start_point.row + 1


def in_loop(node: Node) -> bool:
    """Whether it is inside "while" or "until"."""
    while node := node.parent:
        if node.type == "while_statement":  # also the name of "until"
            return True
    return False


def words(command: Node) -> list[Node]:
    """The command and its arguments, without settings like A=b in front of it."""
    return [n for n in command.named_children if n.type != "variable_assignment"]


def literal(node: Node) -> str | None:
    """The text of a word as Bash would pass it on, or None if it depends on a variable or a command."""
    text = node.text.decode()
    if node.type == "command_name":
        return literal(node.named_children[0]) if node.named_children else text
    if node.type == "raw_string":
        return text[1:-1]
    if node.type == "string":
        plain = all(n.type == "string_content" for n in node.named_children)
        return re.sub(r'\\([$`"\\\n])', r"\1", text[1:-1]) if plain else None
    if node.type in ("word", "number"):
        plain = not node.named_children
        return re.sub(r"\\(.)", r"\1", text) if plain else None
    if node.type == "concatenation":
        parts = [literal(n) for n in node.children]
        return None if None in parts else "".join(parts)
    return None


def commands(node: Node) -> Iterator[tuple[Node, str | None, list[Node]]]:
    """Every command in the script, also inside functions, as (node, name, arguments)."""
    for found in walk(node):
        if found.type == "command" and words(found):
            name, *arguments = words(found)
            yield found, literal(name), arguments
