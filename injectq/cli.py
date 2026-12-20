"""Command-line diagnostics for an importable application container."""

import argparse
import json
import sys
from collections.abc import Sequence
from importlib import import_module
from pathlib import Path

from injectq.core.container import InjectQ
from injectq.diagnostics.validation import DependencyValidator
from injectq.diagnostics.visualization import DependencyVisualizer


def _load_container(reference: str) -> InjectQ:
    module, separator, attribute = reference.partition(":")
    if not module or not attribute or not separator or ":" in attribute:
        msg = "expected module:attribute"
        raise ValueError(msg)
    value = getattr(import_module(module), attribute)
    if not isinstance(value, InjectQ) and callable(value):
        value = value()
    if not isinstance(value, InjectQ):
        msg = "expected an InjectQ instance or a zero-argument factory returning one"
        raise TypeError(msg)
    return value


def _render(container: InjectQ, style: str, *, scopes: bool) -> str:
    visualizer = DependencyVisualizer(container)
    if style == "dot":
        return visualizer.to_dot(include_scopes=scopes)
    if style == "ascii":
        return visualizer.to_ascii(include_scopes=scopes)
    if style == "json":
        return json.dumps(visualizer.to_json(include_scopes=scopes), indent=2)
    return visualizer.to_mermaid(include_scopes=scopes)


def main(argv: Sequence[str] | None = None) -> int:
    """Print the dependency graph or validate a container's bindings."""
    parser = argparse.ArgumentParser(prog="injectq")
    commands = parser.add_subparsers(dest="command", required=True)
    graph = commands.add_parser("graph", help="render a dependency graph")
    graph.add_argument("container", metavar="module:attribute")
    graph.add_argument(
        "--format", choices=("mermaid", "dot", "json", "ascii"), default="mermaid"
    )
    graph.add_argument("--output", type=Path, metavar="FILE")
    graph.add_argument("--no-scopes", action="store_true", help="omit scope labels")
    validate = commands.add_parser("validate", help="check dependency bindings")
    validate.add_argument("container", metavar="module:attribute")
    validate.add_argument("--strict", action="store_true", help="fail on warnings")
    args = parser.parse_args(argv)
    try:
        container = _load_container(args.container)
    except Exception as exc:  # noqa: BLE001 - application factories may raise arbitrary errors
        sys.stderr.write(f"injectq: cannot load {args.container!r}: {exc}\n")
        return 2

    if args.command == "validate":
        result = DependencyValidator(container).validate()
        for error in result.errors:
            sys.stderr.write(f"error: {error}\n")
        for warning in result.warnings:
            sys.stderr.write(f"warning: {warning}\n")
        return int(not result.is_valid or (args.strict and result.has_warnings))

    content = _render(container, args.format, scopes=not args.no_scopes)
    if not content.endswith("\n"):
        content += "\n"
    if args.output is None:
        sys.stdout.write(content)
    else:
        try:
            args.output.write_text(content, encoding="utf-8")
        except OSError as exc:
            sys.stderr.write(f"injectq: {exc}\n")
            return 2
    return 0
