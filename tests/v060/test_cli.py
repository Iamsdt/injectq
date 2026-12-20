"""Exercise diagnostic commands against a real, importable application."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from injectq.cli import main
from injectq.diagnostics.validation import DependencyValidator, ValidationResult


APP = "tests.v060._cli_app"


def test_module_entry_point() -> None:
    run = subprocess.run(  # noqa: S603 - fixed interpreter and local fixture
        [sys.executable, "-m", "injectq", "graph", APP + ":container"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert run.stdout.startswith("graph LR\n")
    assert "Leaf" in run.stdout
    assert "singleton" in run.stdout


@pytest.mark.parametrize("style", ["mermaid", "ascii", "json", "dot"])
def test_graph_formats(
    style: str, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    args = ["graph", APP + ":make_container", "--format", style]
    assert main(args) == 0
    with_scopes = capsys.readouterr().out
    assert "singleton" in with_scopes
    destination = tmp_path / style
    assert main([*args, "--no-scopes", "--output", str(destination)]) == 0
    without_scopes = destination.read_text(encoding="utf-8")
    assert "Leaf" in without_scopes
    assert "singleton" not in without_scopes
    assert not capsys.readouterr().out
    if style == "json":
        scoped = json.loads(with_scopes)
        plain = json.loads(without_scopes)
        assert scoped["nodes"][0]["scope"] == "singleton"
        assert "scope" not in plain["nodes"][0]
        assert "scopes" not in plain["metadata"]
        assert scoped["edges"] == plain["edges"]


@pytest.mark.parametrize(
    "reference",
    ["incomplete", "no_such_app:container", APP + ":absent", APP + ":not_a_container"],
)
def test_bad_reference(reference: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["graph", reference]) == 2
    assert reference in capsys.readouterr().err


def test_validate(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate", APP + ":container"]) == 0
    assert main(["validate", APP + ":invalid"]) == 1
    assert "error:" in capsys.readouterr().err


def test_strict_warnings(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def warn(_validator: DependencyValidator) -> ValidationResult:
        return ValidationResult(warnings=[ValueError("sample warning")])

    monkeypatch.setattr(DependencyValidator, "validate", warn)
    assert main(["validate", APP + ":container"]) == 0
    assert "warning: sample warning" in capsys.readouterr().err
    assert main(["validate", APP + ":container", "--strict"]) == 1
    assert "warning: sample warning" in capsys.readouterr().err


def test_factory_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate", APP + ":broken_factory"]) == 2
    assert "application configuration is missing" in capsys.readouterr().err


def test_output_error(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    assert (
        main(["graph", APP + ":container", "--output", str(tmp_path / "missing" / "g")])
        == 2
    )
    assert capsys.readouterr().err.startswith("injectq: ")
