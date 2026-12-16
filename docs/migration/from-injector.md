---
title: "Migrating from Injector"
description: "Move Python Injector modules, providers, constructor injection and scopes to InjectQ while preserving service lifetimes."
---

# Migrating from Injector

Start with one module and a test for the lifetime of the service it provides.
In InjectQ, the default lifetime depends on how you register the service.
A class binding is a singleton by default. A bare `@provider` runs on every lookup.

## API map

| Injector | InjectQ |
| --- | --- |
| `Injector([AppModule()])` | `container = InjectQ()` followed by `container.install_module(AppModule())` |
| `injector.get(Service)` | `container.get(Service)` |
| `Module.configure(binder)` | Subclass `injectq.Module` and implement `configure(self, binder)` |
| `binder.bind(Store, to=SqlStore, scope=singleton)` | `container.bind(Store, SqlStore, scope="singleton")` or the equivalent on the module's binder |
| `binder.bind(Store, to=SqlStore)` with no scope on either class | `container.bind(Store, SqlStore, scope="transient")` |
| `@provider` and `@singleton` on a module method | `@provider(scope="singleton")` on a `ProviderModule` method |
| `@singleton` on a class | `@singleton(container=container)` registers the class on that container |
| `@inject` on `__init__` | Keep the type hints for `container.get()`. Use `@inject(container=container)` for direct calls. |

## Keep one shared store per container

These examples make two independent checkouts that share a store. Both assertions
matter. Checking only the store would miss an accidentally shared checkout.

### Before (Injector)

```python
from injector import Injector, Module, inject, provider, singleton


class Store:
    pass


class Checkout:
    @inject
    def __init__(self, store: Store):
        self.store = store


class AppModule(Module):
    @provider
    @singleton
    def provide_store(self) -> Store:
        return Store()


injector = Injector([AppModule()])
first = injector.get(Checkout)
second = injector.get(Checkout)
assert first is not second
assert first.store is second.store
```

### After (InjectQ)

```python
from injectq import InjectQ, ProviderModule, provider


class Store:
    pass


class Checkout:
    def __init__(self, store: Store):
        self.store = store


class AppModule(ProviderModule):
    @provider(scope="singleton")
    def provide_store(self) -> Store:
        return Store()


container = InjectQ()
container.install_module(AppModule())
container.bind(Checkout, Checkout, scope="transient")
container.validate()

first = container.get(Checkout)
second = container.get(Checkout)
assert first is not second
assert first.store is second.store

fake = Store()
with container.override(Store, fake):
    assert container.get(Checkout).store is fake
assert container.get(Checkout).store is first.store
```

The provider's return type supplies the lookup key. For a module that also
overrides `configure`, call `super().configure(binder)` to register the
[provider methods](../modules/overview.md) before adding other bindings.

Call `container.validate()` after installing your modules to catch missing
dependencies and cycles before creating any instances.

The [override](../testing/overrides.md) affects new resolutions. A checkout you
already hold keeps its original store. If a provider becomes asynchronous,
use `await container.aget(Checkout)` inside an async function to resolve the
whole dependency chain.

## Replace a custom scope

If your Injector `Scope` subclass caches one instance per request, bind the
service with `scope="request"` and enter `with container.scope("request"):`
around each request. For a different boundary, register a name before binding
the service:

```python
from injectq import InjectQ


class BatchCache:
    pass


container = InjectQ()
container.register_scope("batch")
container.bind(BatchCache, BatchCache, scope="batch")

with container.scope("batch"):
    cache = container.get(BatchCache)
    assert container.get(BatchCache) is cache

with container.scope("batch"):
    assert container.get(BatchCache) is not cache
```

A [named scope](../scopes/scoped-services.md) handles reuse within a block.
If your old scope also implements eviction or tenant selection, preserve that
logic separately.

## Check collection and qualified keys

- **Multibinding.** InjectQ has no direct equivalent of `Binder.multibind`.
  Repeated bindings for one key replace each other by default. To collect
  plugins, write one provider returning `list[Plugin]` and assemble the list
  in the order you need.
- **Annotated keys.** An explicit `container.get(Annotated[Store, "read"])`
  can retrieve a binding registered with that key. Constructor resolution can
  strip the metadata and look up `Store` instead. Use distinct types such as
  `ReadStore` and `WriteStore` for automatic injection, or resolve
  [string keys](../injection-patterns/dict-interface.md) explicitly in a provider.
