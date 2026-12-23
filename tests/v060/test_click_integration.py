"""Command invocations use their own request scope and keep framework arguments."""

import subprocess
import sys
from typing import Annotated

import pytest

from injectq import ContainerContext, Inject, InjectQ, inject
from injectq.integrations.click import inject_command
from injectq.utils import ScopeError


class Service:
    pass


def test_import_does_not_load_optional_frameworks():
    source = """
import sys
from injectq.integrations.click import inject_command
assert 'click' not in sys.modules
assert 'typer' not in sys.modules
"""
    subprocess.run([sys.executable, "-c", source], check=True)  # noqa: S603


def test_click_command_shares_service_within_invocation_only():
    click = pytest.importorskip("click")
    runner = pytest.importorskip("click.testing").CliRunner()

    outer, container = InjectQ(), InjectQ()
    container.bind(Service, Service, scope="request")
    seen: list[Service] = []
    closed: list[Service] = []

    def on_close(service: Service) -> None:
        assert InjectQ.get_instance() is container
        closed.append(service)

    @click.command()
    @click.option("--count", type=int, required=True)
    @inject_command(container)
    @inject
    def command(count: int, service: Service) -> None:
        assert ContainerContext.get_current() is container
        assert service is container.get(Service)
        seen.append(service)
        container.current_exit_stack("request").callback(on_close, service)
        click.echo(count + 1)

    with outer.context():
        for n in (2, 4):
            result = runner.invoke(command, ["--count", str(n)])
            assert result.exit_code == 0, result.exception
            assert result.output.strip() == str(n + 1)
            assert ContainerContext.get_current() is outer
            assert closed == seen
            with pytest.raises(ScopeError):
                container.get(Service)
    assert seen[0] is not seen[1]


@pytest.mark.parametrize("framework", ["click", "typer"])
def test_command_releases_scope_on_exception(framework):
    cli = pytest.importorskip(framework)
    runner = pytest.importorskip(f"{framework}.testing").CliRunner()
    app = cli.Typer() if framework == "typer" else cli
    outer, container = InjectQ(), InjectQ()
    container.bind(Service, Service, scope="request")
    closed: list[Service] = []
    error = ValueError("command failed")

    @app.command()
    @inject_command(container)
    @inject
    def command(service: Service = Inject[Service]) -> None:
        container.current_exit_stack("request").callback(closed.append, service)
        raise error

    with outer.context():
        result = runner.invoke(app if framework == "typer" else command)
        assert result.exception is error
        assert len(closed) == 1
        assert ContainerContext.get_current() is outer
        with pytest.raises(ScopeError):
            container.get(Service)


def test_typer_exposes_argument_and_option_but_not_injected_service():
    typer = pytest.importorskip("typer")
    runner = pytest.importorskip("typer.testing").CliRunner()

    class LocalService:
        pass

    app = typer.Typer()
    container = InjectQ()
    service = LocalService()
    container.bind_instance(LocalService, service)
    # Registering a CLI parameter's type must not turn it into a hidden service.
    container.bind_instance(int, 99)

    @app.command()
    @inject_command(container)
    @inject
    def greet(
        name: str,
        count: Annotated[int, typer.Option("--repeat")] = 1,
        backend: "LocalService" = Inject[LocalService],
    ) -> None:
        assert backend is service
        typer.echo(name * count)

    result = runner.invoke(app, ["Ada", "--repeat", "2"])
    assert result.exit_code == 0, result.exception
    assert result.output.strip() == "AdaAda"

    default = runner.invoke(app, ["Ada"])
    assert default.exit_code == 0, default.exception
    assert default.output.strip() == "Ada"

    help_result = runner.invoke(app, ["--help"])
    assert help_result.exit_code == 0, help_result.exception
    assert "backend" not in help_result.output.lower()


def test_async_commands_are_not_silently_run():
    pytest.importorskip("click")

    @inject
    async def command() -> None:
        pass

    with pytest.raises(TypeError, match="(?i)async"):
        inject_command(InjectQ())(command)
