---
description: "Share an InjectQ container with Click or Typer, with one request scope per command invocation."
---

# Click and Typer

Install `pip install 'injectq[click]'` for Click or `pip install 'injectq[typer]'` for Typer. Both use the same `inject_command` decorator. It activates your container and opens a fresh `"request"` scope each time the callback runs. The scope closes and the previous container is restored even if the callback raises.

For the examples, save this as `services.py`. In a project with an existing container, import that container and its services instead.

```python
from injectq import InjectQ


class Greeter:
    def greet(self, name: str) -> str:
        return f"Hello, {name}!"


container = InjectQ()
container.bind(Greeter, Greeter, scope="request")
```

## Click

Save as `click_app.py` and run `python click_app.py --name Ada` to print `Hello, Ada!`.

```python
import click
from injectq import Inject, inject
from injectq.integrations.click import inject_command
from services import Greeter, container


@click.command()
@click.option("--name", required=True)
@inject_command(container)
@inject
def greet(name: str, service: Greeter = Inject[Greeter]) -> None:
    click.echo(service.greet(name))


if __name__ == "__main__":
    greet()
```

## Typer

Save as `typer_app.py` and run `python typer_app.py Ada`. Typer reads `name` from the command line; the explicit `Inject[Greeter]` default keeps the service out of Typer's arguments and help.

```python
import typer
from injectq import Inject, inject
from injectq.integrations.click import inject_command
from services import Greeter, container

app = typer.Typer()


@app.command()
@inject_command(container)
@inject
def greet(name: str, service: Greeter = Inject[Greeter]) -> None:
    typer.echo(service.greet(name))


if __name__ == "__main__":
    app()
```

Keep the decorators in this order: Click or Typer registers the command, `inject_command` sets up the scope, and [`@inject`](../injection-patterns/inject-decorator.md) fills in the missing services.

## Async work

`inject_command` is for synchronous callbacks; it does not start an event loop. For async dependencies, use a synchronous command entry point and let your application decide how to run the coroutine. For example, in `async_app.py`:

```python
import asyncio

import click
from injectq import inject
from services import Greeter, container


@inject
async def render(name: str, service: Greeter) -> str:
    return service.greet(name)


async def run(name: str) -> str:
    with container.context():
        async with container.async_scope("request"):
            return await render(name)


@click.command()
@click.argument("name")
def greet(name: str) -> None:
    click.echo(asyncio.run(run(name)))


if __name__ == "__main__":
    greet()
```

Run `python async_app.py Ada`. Here the standalone CLI owns the event loop. If the caller already runs a loop, await `run(name)` there instead.
