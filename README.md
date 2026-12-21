# InjectQ
[![PyPI version](https://badge.fury.io/py/injectq.svg)](https://pypi.org/project/injectq/)
[![Python versions](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14%20%7C%203.15-blue.svg)](https://pypi.org/project/injectq/)
[![License](https://img.shields.io/github/license/Iamsdt/injectq.svg)](https://github.com/Iamsdt/injectq/blob/main/LICENSE)
[![codecov](https://codecov.io/gh/Iamsdt/injectq/graph/badge.svg)](https://codecov.io/gh/Iamsdt/injectq)
[![CodSpeed](https://img.shields.io/endpoint?url=https://codspeed.io/badge.json)](https://codspeed.io/Iamsdt/injectq)


InjectQ is a modern, lightweight Python dependency injection library focused on clarity, type-safety, and seamless framework integration.

## Documentation
Full documentation is hosted at [Documentation](https://iamsdt.github.io/injectq/) and the repository `docs/` contains the source.

## Build with AI

Paste this into Claude Code, Codex, Copilot, Antigravity or any coding agent:

```text
Fetch https://iamsdt.github.io/injectq/prompt.md and follow it to build with InjectQ.
```

Machine-readable docs: [prompt.md](https://iamsdt.github.io/injectq/prompt.md), [skill.md](https://iamsdt.github.io/injectq/skill.md), [llms.txt](https://iamsdt.github.io/injectq/llms.txt), [llms-full.txt](https://iamsdt.github.io/injectq/llms-full.txt).

## Key features

- Simple dict-like API for quick starts
- Decorator- and type-based injection (`@inject`, `Inject[T]`), for sync, async and generator functions
- Type-friendly: `get`, `aget`, `try_get` and `atry_get` are typed with overloads, so `container.get(Service)` is a `Service` (abstract classes as keys trigger mypy's `type-abstract` check)
- One resolver compiled per service (generated code, or plain closures with `InjectQ(debug=True)`)
- Scopes: `@singleton`, `@transient`, `@scoped("request")`. A request scope is one `with container.scope("request"):` block, sync or async, with exit stacks and `@resource` cleanup
- Safe under threads and asyncio: the current container, scopes and overrides live in `ContextVar`s
- Context-local overrides for tests: `container.override(Key, fake)` reaches every service that depends on `Key`
- Integrations for FastAPI, FastMCP and Taskiq as optional extras: the right container and a request scope for every request, message or task
- Factory and async factory support, and hybrid factory methods that mix DI with manual arguments (`invoke()`, `ainvoke()`)
- Modules and providers, validation (`validate()`, `compile()`), a dependency graph and a profiler
- Supports Python 3.10 through 3.15, including Python 3.15 lazy imports (PEP 810)

## Benchmarks

injectq compared with 13 other Python dependency injection libraries on the same object graphs. Every library first passes the same correctness checks (types, singleton identity, fresh transients, request-scope isolation), then is timed in its own process. Lower is better.

injectq does well in most of these scenarios, but not in all of them: [where injectq is not the fastest](https://iamsdt.github.io/injectq/benchmarks/#where-injectq-is-not-the-fastest) lists the cases where other libraries are faster.

<!-- BENCH:README_TABLE -->
| µs/op (median, lower is better) | S1 singleton | S2 transient chain | S3 wide graph | S4 request scope | S5 injected call | S6 async chain |
|---|--:|--:|--:|--:|--:|--:|
| **injectq** | 0.066 | **0.278** | **0.505** | **0.884** | **0.193** | **0.402** |
| aioinject [1] | 0.309 | 0.930 | 2.006 | 2.546 | n/a | 1.102 |
| dependency-injector [2] | **0.026** | 0.697 | 1.967 | n/a | 0.706 | 36.7 |
| dishka [3] | 0.334 | 0.606 | 1.250 | 1.839 | 1.285 | 1.131 |
| diwire [4] | 0.435 | 0.873 | 1.175 | 5.813 | 10.1 | 1.114 |
| inject [5] | 0.181 | 5.866 | 16.1 | n/a | 3.245 | n/a |
| injector [6] | 1.586 | 51.8 | 116 | 19.8 | 22.4 | n/a |
| kink [7] | 0.164 | 4.542 | 16.2 | n/a | 2.572 | n/a |
| lagom [8] | 0.172 | 6.137 | 14.2 | n/a | 1.772 | n/a |
| punq [9] | 1.389 | 50.2 | 119 | n/a | n/a | n/a |
| rodi [10] | 0.340 | 0.924 | 2.249 | 0.946 | 1.192 | n/a |
| svcs [11] | 0.201 | 2.758 | 9.410 | 2.213 | n/a | 3.311 |
| that-depends [12] | 0.073 | 1.105 | 4.082 | 27.9 | 3.906 | 1.693 |
| wireup [13] | 0.102 | 0.560 | 1.695 | 1.171 | 0.280 | 0.713 |
| _hand-written (floor)_ | _0.020_ | _0.180_ | _0.381_ | _0.392_ | _0.038_ | _0.227_ |

Bold: fastest DI library in the column (hand-written excluded). n/a: the library has no such feature.

<details>
<summary>Setup notes per library ([1]-[13])</summary>


[1] **aioinject**: sync `SyncContainer` for S1-S5/S7, async `Container` for S6; transients registered in the lifetime scope to resolve from the root context. n/a: S5 no generic injection decorator (per-framework `inject` only).

[2] **dependency-injector**: S6 uses providers in async mode. n/a: S4 no enter/exit request scope (only context-local singletons, a different mechanism).

[3] **dishka**: no transient lifetime; `cache=False` is its equivalent.

[4] **diwire**: default `SCOPED` lifetime at the root scope = singleton; transient via `Lifetime.TRANSIENT`; S5 passes `diwire_resolver=` explicitly.

[5] **inject**: one global injector; singletons via `bind_to_constructor`, transients via `bind_to_provider`, constructors wired with `autoparams`. n/a: S4 no request scope; S6 no async resolution.

[6] **injector**: request scope is a custom `Scope` subclass (cache swapped on enter/exit); constructors need `@inject` (applied to the benchmark classes). n/a: S6 no async API.

[7] **kink**: `@inject` on a class registers it (singleton; `use_factory=True` = transient) and mutates `__init__`; S7 restores `__init__` before re-decorating. n/a: S4 no request scope; S6 no async resolution.

[8] **lagom**: unregistered classes are autowired as transient. n/a: S4 no request scope; S6 no async resolution.

[9] **punq**: transient is the default scope. n/a: S4 no request scope (only transient and singleton); S5 no injection decorator; S6 no async API.

[10] **rodi**: resolved with `provider.get` / `provider.exec` (each call creates an activation scope); S7 includes `build_provider()`, which validates and wires eagerly. n/a: S6 no async resolution (sync only).

[11] **svcs**: caches per `Container`, so transient = a new `Container` per operation (its construction is timed). n/a: S5 no generic injection decorator (framework integrations only).

[12] **that-depends**: S5 with `@inject(scope=None)`; S4 via a `ContextResource` in `ContextScopes.REQUEST`.

[13] **wireup**: transients and scoped services resolve from a scope: S2, S3, S6 use one long-lived scope, S4/S5 enter one per operation.

</details>

_14 libraries, Intel64 Family 6 Model 151 Stepping 5, GenuineIntel, CPython 3.13.12, median of 25 repeats, 2026-12-21. Full table, chart and method: `docs/benchmarks.md`._
<!-- /BENCH:README_TABLE -->

![Benchmark chart: injectq vs 13 Python DI libraries, µs per operation, log scale](https://raw.githubusercontent.com/Iamsdt/injectq/main/docs/assets/benchmarks.svg)

Scenarios: **S1** resolve a cached singleton, **S2** a 3-level transient chain, **S3** a wide graph (5 transients sharing a singleton), **S4** enter a request scope, resolve, exit, **S5** call an `@inject` function with 3 dependencies, **S6** S2 through the async API.
Full results, the chart, method and per-library notes: [Benchmarks](https://iamsdt.github.io/injectq/benchmarks/) ([source](docs/benchmarks.md)). Raw JSON for every run: [`benchmarks/results/`](benchmarks/results/). Reproduce with `make bench-compare`.

## Upgrading from 0.5

0.6 changes how the current container, scopes, overrides and `get()` on async factories behave, and it renames or removes some names. Read the [0.6 migration guide](docs/migration-0.6.md) ([online](https://iamsdt.github.io/injectq/migration-0.6/)). It lists every change with before and after code. To find old names in your code, run your tests with `pytest -W error::DeprecationWarning`.

## Using an AI coding agent?

Using an AI coding agent (Claude Code, Cursor, Copilot, ...)? Give it [docs/skill.md](https://raw.githubusercontent.com/Iamsdt/injectq/main/docs/skill.md): one file with everything it needs to use injectq correctly: recommended approach, API, pitfalls, limitations and benchmarks. Rendered page: [AI Agent Skill](https://iamsdt.github.io/injectq/skill/).

## Quick Start (recommended pattern)

Prefer the exported global `InjectQ.get_instance()` container in examples and application code. It uses the active context container when present, otherwise falls back to a global singleton.

```python
from injectq import InjectQ, inject, singleton

container = InjectQ.get_instance()

# Basic value binding
container[str] = "Hello, World!"

@singleton
class UserService:
    def __init__(self, message: str):
        self.message = message

    def greet(self) -> str:
        return f"Service says: {self.message}"

@inject
def main(service: UserService) -> None:
    print(service.greet())

if __name__ == "__main__":
    main()  # Prints: Service says: Hello, World!
```

Notes:
- Use `container[...]` for simple bindings and values.
- Use `@inject` and `Inject[T]` for function/class injection.

### Scopes and tests

```python
from injectq import InjectQ, ScopeError, scoped

container = InjectQ()
container.activate()          # decorators and @inject use this container


@scoped("request")
class Session: ...


with container.scope("request"):
    assert container[Session] is container[Session]   # one per block

try:
    container[Session]        # outside a block
except ScopeError:
    print("no active request scope")


class Mailer:
    def send(self) -> str:
        return "sent"


class FakeMailer(Mailer):
    def send(self) -> str:
        return "fake"


container.bind(Mailer, Mailer)
with container.override(Mailer, FakeMailer()):            # tests: swap one dependency
    assert container[Mailer].send() == "fake"
```

## Enhanced Features

### Nullable Dependencies

InjectQ supports binding `None` values for optional dependencies using the `allow_none` parameter:

```python
from injectq import InjectQ

container = InjectQ()

# Optional service - can be None
class EmailService:
    def send_email(self, to: str, message: str) -> str:
        return f"Email sent to {to}: {message}"

class NotificationService:
    def __init__(self, email_service: EmailService | None = None):
        self.email_service = email_service

    def notify(self, message: str) -> str:
        if self.email_service:
            return self.email_service.send_email("user", message)
        return f"Basic notification: {message}"

# Bind None for optional dependency
container.bind(EmailService, None, allow_none=True)
container.bind(NotificationService, NotificationService)

service = container.get(NotificationService)
print(service.notify("Hello"))  # Prints: Basic notification: Hello
```

### Abstract Class Validation

InjectQ automatically prevents binding abstract classes and raises a `BindingError` during binding (not at resolution time):

```python
from abc import ABC, abstractmethod
from injectq import InjectQ
from injectq.utils.exceptions import BindingError

class PaymentProcessor(ABC):  # Abstract class
    @abstractmethod
    def process_payment(self, amount: float) -> str:
        pass

class CreditCardProcessor(PaymentProcessor):  # Concrete implementation
    def process_payment(self, amount: float) -> str:
        return f"Processing ${amount} via credit card"

container = InjectQ()

# This will raise BindingError immediately
try:
    container.bind(PaymentProcessor, PaymentProcessor)  # Error!
except BindingError:
    print("Cannot bind abstract class")

# This works fine
container.bind(PaymentProcessor, CreditCardProcessor)  # OK
```

See `examples/enhanced_features_demo.py` for a complete demonstration.

### 🆕 Hybrid Factory Methods

The new `invoke()` and `ainvoke()` methods combine dependency injection with manual arguments:

```python
from injectq import InjectQ

container = InjectQ()
container.bind(Database, Database)
container.bind(Cache, Cache)

# Factory that needs both DI dependencies and runtime arguments
def create_user_service(db: Database, cache: Cache, user_id: str):
    return UserService(db, cache, user_id)

container.bind_factory("user_service", create_user_service)

# ❌ Old way - verbose
db = container[Database]
cache = container[Cache]
service = container.call_factory("user_service", db, cache, "user123")

# ✅ New way - automatic DI + manual args
service = container.invoke("user_service", user_id="user123")
# Database and Cache auto-injected, only provide user_id!

# Also works with async
service = await container.ainvoke("async_service", batch_size=100)
```

**When to use `invoke()`:**
- Factory needs some DI dependencies + some runtime arguments
- You want cleaner code without manual resolution
- Mix configuration from container with user input

See `examples/factory_api_showcase.py` and `docs/injection-patterns/factory-methods.md` for details.

## Installation

Install from PyPI:

```bash
pip install injectq
```

Optional framework integrations (install only what you need):

```bash
pip install injectq[fastapi]   # FastAPI integration (optional)
pip install injectq[fastmcp]   # FastMCP integration (optional)
pip install injectq[taskiq]    # Taskiq integration (optional)
```

### Supported Python versions

InjectQ supports Python 3.10 and above, and is tested on 3.10 through 3.15.

#### Python 3.15 lazy imports

InjectQ 0.5.0+ works with Python 3.15 explicit lazy imports ([PEP 810](https://peps.python.org/pep-0810/)). Your imports and decorators stay the same. Lazy imports pay off for your own slow or rarely used modules (here, `reports`). You can turn them on in three ways:

```python
# 1. Per module: list modules to import lazily. Ignored on Python 3.10-3.14.
__lazy_modules__ = ["reports"]
import reports

# 2. Per import: the `lazy` keyword. Python 3.15+ only (SyntaxError before).
lazy import reports
```

```bash
# 3. Whole process
PYTHON_LAZY_IMPORTS=all python app.py   # or: python -X lazy_imports=all app.py
```

**One thing to check:** `@singleton`, `@transient`, `@scoped`, `@register_as` and top-level `container.bind(...)` register services when their module is imported. With lazy imports, a module you import *only* for that registration (`import services`) is never loaded, so resolving its services fails with `DependencyNotFoundError`. Load such modules eagerly before resolving, for example:

```python
import importlib

importlib.import_module("services")  # always runs immediately
```

See [Python 3.15 Lazy Imports](https://iamsdt.github.io/injectq/getting-started/lazy-imports/) for the other fixes and [`examples/python315_lazy_imports/`](examples/python315_lazy_imports/) for a runnable demo, and test your whole application before turning on global lazy mode in production.

## Where to look next

- `docs/getting-started/installation.md` — installation and verification
- `docs/getting-started/lazy-imports.md` — Python 3.15 lazy imports ([runnable example](examples/python315_lazy_imports/))
- `docs/injection-patterns/dict-interface.md` — dict-like API
- `docs/injection-patterns/inject-decorator.md` — `@inject` usage
- `docs/injection-patterns/factory-methods.md` — factory patterns (DI, parameterized, hybrid)
- `docs/migration-0.6.md` — upgrading from 0.5
- `docs/core-concepts/context-and-concurrency.md` — tasks, threads and the current container
- `docs/scopes/scoped-services.md` and `docs/scopes/resources.md` — request scopes and cleanup
- `docs/testing/overrides.md` — overrides for tests
- `docs/integrations/` — integration guides for FastAPI, FastMCP and Taskiq

## Contributors

[![Contributors](https://contrib.rocks/image?repo=Iamsdt/injectq)](https://github.com/Iamsdt/injectq/graphs/contributors)

## License

Apache License 2.0, copyright Shudipto Trafder and InjectQ contributors. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Contributions are accepted under the same license.

## Run tests with coverage

Activate the project's virtualenv and run pytest (coverage threshold is configured to 73%):

```bash
source .venv/bin/activate
python -m pytest
```

Coverage reports are written to `htmlcov/` and `coverage.xml`.

## Running the benchmarks

```bash
make bench          # injectq only, checked against benchmarks/baseline.json
make bench-compare  # injectq vs the other DI libraries, in an isolated venv
```

See [`benchmarks/README.md`](benchmarks/README.md) for the scenarios, the result files and how to add a library.
