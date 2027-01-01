---
title: "Migrating from Dependency Injector"
description: "Move a wired Python application from dependency-injector to InjectQ and check instance reuse, overrides, module boundaries and cleanup."
---

# Migrating from Dependency Injector

Start with a test for which objects should be shared. In InjectQ, `bind`
defaults to a singleton and `bind_factory` defaults to a new result per
lookup. A direct translation of every provider to `bind` can accidentally
turn a factory into a singleton.

Each Python block below runs as a separate file. Install `dependency-injector`
for the **Before** examples and `injectq` for **After**.

## API map

| Dependency Injector | InjectQ |
| --- | --- |
| `containers.DeclarativeContainer` and `app.service()` | Create `app = InjectQ()`, register bindings, then call `app.get(Service)`. |
| `providers.Singleton(Service)` | `app.bind(Service, Service, scope="singleton")` |
| `providers.Factory(Service)` | `app.bind(Service, Service, scope="transient")` |
| `providers.Callable(make_service, ...)` | `app.bind_factory(Service, make_service)` injects the factory's parameters. |
| `providers.Configuration()` and `providers.Object(value)` | Load settings in application code, then use `app.bind_instance(Settings, value)`. |
| `providers.Resource(open_session)` | Use `@resource` for container-managed cleanup or `managed_resource` for one block. |
| A service shared for one request | Bind with `scope="request"` and enter `app.scope("request")` or `app.async_scope("request")`. |
| `@inject`, `Provide[App.service]` and `app.wire(...)` | Use `@inject(container=app)` with a type annotation or an explicit `Inject[Service]` default. |
| `app.service.override(...)` | Use `app.override(Service, fake)` or `override_dependency(Service, fake, container=app)`. |
| `providers.Container(Services)` | Install a `Module` or `ProviderModule` on the receiving container. |

## Move a small app

A ticket desk issues a new ticket for each customer. Each call gets a fresh
desk, but every desk uses the same counter. A test temporarily changes the
prefix. Both programs print `A-1 Ada`, `T-2 Bo` and `A-3 Cy` on separate lines.

### Before — wire named providers

```python
from dataclasses import dataclass

from dependency_injector import containers, providers
from dependency_injector.wiring import Provide, inject


@dataclass
class Counter:
    value: int = 0


@dataclass
class Desk:
    counter: Counter
    prefix: str

    def issue(self, name: str) -> str:
        self.counter.value += 1
        return f"{self.prefix}-{self.counter.value} {name}"


class App(containers.DeclarativeContainer):
    config = providers.Configuration()
    counter = providers.Singleton(Counter)
    desk = providers.Factory(Desk, counter=counter, prefix=config.prefix)


@inject
def ticket(name: str, desk: Desk = Provide[App.desk]) -> str:
    return desk.issue(name)


app = App()
app.config.from_dict({"prefix": "A"})
app.wire(modules=[__name__])
assert app.desk() is not app.desk()
assert app.desk().counter is app.counter()
print(ticket("Ada"))
with app.config.prefix.override("T"):
    print(ticket("Bo"))
print(ticket("Cy"))
```

### After — resolve annotated parameters

```python
from dataclasses import dataclass

from injectq import Inject, InjectQ, inject


@dataclass
class Counter:
    value: int = 0


@dataclass
class Desk:
    counter: Counter
    prefix: str

    def issue(self, name: str) -> str:
        self.counter.value += 1
        return f"{self.prefix}-{self.counter.value} {name}"


app = InjectQ()
app.bind_instance("prefix", "A")
app.bind(Counter, Counter)
app.bind(Desk, Desk, scope="transient")


@inject(container=app)
def ticket(name: str, desk: Desk = Inject[Desk]) -> str:
    return desk.issue(name)


assert app.get(Desk) is not app.get(Desk)
assert app.get(Desk).counter is app.get(Counter)
print(ticket("Ada"))
with app.override("prefix", "T"):
    print(ticket("Bo"))
print(ticket("Cy"))
```

InjectQ resolves `counter` by its `Counter` annotation. The string key
`"prefix"` matches the constructor parameter name, so other strings need no
global `str` binding. The [inject decorator](../injection-patterns/inject-decorator.md)
can also fill a missing `desk: Desk` from the annotation alone. `Inject[Desk]`
makes the key explicit. There is no `wire()` call.

The [override](../testing/overrides.md) affects new resolutions. An existing
desk still holds the prefix it received at construction.

## Group providers into modules

A sub-container exposes providers through its name. InjectQ installs bindings
into the same container. Check for duplicate keys when combining modules.

### Before — a sub-container and a callable

```python
from dependency_injector import containers, providers


class Labels(containers.DeclarativeContainer):
    prefix = providers.Object("west")
    heading = providers.Callable(str.upper, prefix)


def label(heading: str) -> str:
    return f"[{heading}]"


class App(containers.DeclarativeContainer):
    labels = providers.Container(Labels)
    label = providers.Callable(label, labels.heading)


app = App()
assert app.label() == "[WEST]"
with app.labels.prefix.override("east"):
    assert app.label() == "[EAST]"
assert app.label() == "[WEST]"
```

### After — modules and a factory

```python
from dataclasses import dataclass

from injectq import InjectQ, Module, ProviderModule, provider
from injectq.testing import override_dependency


@dataclass
class Settings:
    prefix: str


class Defaults(Module):
    def configure(self, binder):
        binder.bind_instance(Settings, Settings("west"))


class Labels(ProviderModule):
    @provider
    def heading(self, settings: Settings) -> str:
        return settings.prefix.upper()


def label(heading: str) -> str:
    return f"[{heading}]"


app = InjectQ()
app.install_module(Defaults())
app.install_module(Labels())
app.bind_factory("label", label)
assert app.get("label") == "[WEST]"
with override_dependency(Settings, Settings("east"), container=app):
    assert app.get("label") == "[EAST]"
assert app.get("label") == "[WEST]"
```

The [provider method](../modules/overview.md) registers its return type as
the key. Here `heading: str` receives that value and `"label"` names the
formatted result. A bare `@provider` runs on each lookup. Use
`@provider(scope="singleton")` to reuse the result.

## Set the cleanup boundary

### Before — close a resource explicitly

```python
from contextlib import contextmanager
from io import StringIO

from dependency_injector import providers


@contextmanager
def buffer():
    with StringIO() as stream:
        yield stream


resource = providers.Resource(buffer)
first = resource()
assert resource() is first
resource.shutdown()
assert first.closed
```

### After — close at the end of each request

```python
import asyncio
from collections.abc import Iterator
from io import StringIO

from injectq import InjectQ, managed_resource, resource


app = InjectQ()


@resource("request", container=app)
def buffer() -> Iterator[StringIO]:
    with StringIO() as stream:
        yield stream


with app.scope("request"):
    first = app.get(StringIO)
    assert app.get(StringIO) is first
assert first.closed


async def handle_request():
    async with app.async_scope("request"):
        second = await app.aget(StringIO)
        assert second is not first
    assert second.closed


asyncio.run(handle_request())

with managed_resource(StringIO, cleanup=lambda stream: stream.close()) as local:
    local.write("one block")
assert local.closed
```

For a shared [resource](../scopes/resources.md), use `@resource(container=app)`
and call `app.shutdown()` at application shutdown. Use an async scope and
`aget` when a dependency needs asynchronous setup.

## What needs a different design

- **Configuration files.** [Configuration](https://python-dependency-injector.ets-labs.org/providers/configuration.html)
  can read YAML and INI files. InjectQ's `ConfigurationModule` registers
  values from a dictionary. Parse and validate files before registration.
- **Provider selection.** There is no direct counterpart to
  [Selector](https://python-dependency-injector.ets-labs.org/providers/selector.html).
  Choose a binding during setup for a fixed option, or use a factory for a
  choice that changes between calls.
- **Provider implementations.** [Dependency Injector](https://python-dependency-injector.ets-labs.org/)
  uses Cython. Its compiled providers have no direct equivalent in InjectQ.
  Register your application classes and functions with InjectQ and measure
  performance-sensitive paths again.
