# InjectQ 0.8.0 Release Notes

This release adds a command line tool for inspecting containers and support for Click and Typer commands, makes request scopes faster, and changes the license to Apache 2.0. Upgrading from 0.7.1 needs no code changes.

## License change

**InjectQ is now licensed under the Apache License 2.0.** Versions up to 0.7.1 were released under the MIT license and stay under it. See [LICENSE](https://github.com/Iamsdt/injectq/blob/main/LICENSE) and [NOTICE](https://github.com/Iamsdt/injectq/blob/main/NOTICE).

## Added

**Command line tool ([#38](https://github.com/Iamsdt/injectq/pull/38)).** Point it at a container, or at a factory that takes no arguments and returns one:

```console
$ injectq graph myapp.container:make_container
$ injectq graph myapp.container:make_container --format dot --output graph.dot
$ injectq validate myapp.container:make_container --strict
```

- `graph` prints the dependency graph as Mermaid (the default), DOT, JSON or ASCII.
- `validate` checks the bindings and can run in CI. It exits with 0 for a valid container, 1 for validation errors (or warnings with `--strict`), and 2 for incorrect usage or a container that could not be loaded.

`python -m injectq` works the same way. Both commands import your application's module. See the [command line guide](https://iamsdt.github.io/injectq/cli/).

**Mermaid export ([#35](https://github.com/Iamsdt/injectq/pull/35)).** `DependencyVisualizer(container).to_mermaid()` returns a flowchart that GitHub renders directly in Markdown.

**Click and Typer commands ([#44](https://github.com/Iamsdt/injectq/pull/44)).** `inject_command(container)` runs each command with your container and a fresh request scope, which closes when the command ends or raises:

```python
@app.command()                 # a typer.Typer() app
@inject_command(container)     # from injectq.integrations.click
@inject
def greet(name: str, service: Greeter = Inject[Greeter]) -> None:
    typer.echo(service.greet(name))
```

Install with `pip install "injectq[click]"` or `pip install "injectq[typer]"`. With Typer, write injected parameters with the `= Inject[Service]` default as above; a bare `service: Greeter` or `Annotated[...]` parameter is read as a command argument. `inject_command` is for sync commands; the [Click and Typer guide](https://iamsdt.github.io/injectq/integrations/cli/) shows the async pattern.

## Performance

- Request scopes are cheaper to enter and leave ([#41](https://github.com/Iamsdt/injectq/pull/41)). Entering a scope, resolving one service and leaving was about 12% faster than 0.7.1 in a local comparison.
- Plain `get()` calls use a single dispatch map ([#42](https://github.com/Iamsdt/injectq/pull/42)). Cached singleton lookups and `@inject` calls showed no clear change in the same comparison.

Comparisons with other libraries are on the [benchmarks page](https://iamsdt.github.io/injectq/benchmarks/).

## Docs

- [Migration guide from Injector](https://iamsdt.github.io/injectq/migration/from-injector/) ([#32](https://github.com/Iamsdt/injectq/pull/32)).
- Recipe for binding and overriding `pydantic-settings` models ([#37](https://github.com/Iamsdt/injectq/pull/37)).

## Deprecations

The names deprecated in 0.6 still work and still emit a `DeprecationWarning`. They will be removed in 1.0.

## Contributors

Thank you to everyone who contributed to this release:

- **@AbdullahArif17**: migration guide from Injector (#32), more reliable async test (#36), `pydantic-settings` recipe (#37)
- **@Anakintano**: Click and Typer support (#44)
- **@ImagineNotChetng**: Mermaid export (#35), command line tool (#38)
- **@Mothilal-M**: benchmark warm-up (#40), faster request scopes (#41), single dispatch map for `get()` (#42), refreshed benchmark tables (#43)
- **@Iamsdt**: Apache 2.0 license change, Codecov (#33) and CodSpeed (#34) in CI, dispatch cache fix (#42), release preparation (#45)

## Full changelog

https://github.com/Iamsdt/injectq/compare/v0.7.1...v0.8.0
