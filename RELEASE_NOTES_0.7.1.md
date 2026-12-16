# InjectQ 0.7.1 Release Notes

A maintenance release. No API changes. Upgrading from 0.7.0 needs no code changes.

## Fixed

**Taskiq: type checkers reported injected parameters as required in `.kiq()` ([#17](https://github.com/Iamsdt/injectq/issues/17)).**

Pyright and Pylance build the signature of `.kiq()` from the task function's parameters. A parameter without a default is required, even when it is wrapped in `Annotated[...]`. The docs showed the `Annotated` form, so calling `.kiq()` without the service failed type checking.

The docs, the agent guide (`skill.md`) and the `InjectTaskiq` docstring now use the default-value form:

```python
@broker.task
async def send_welcome_email(
    user_id: str,
    service: SendWelcomeMessageService = InjectTaskiq(SendWelcomeMessageService),
) -> None:
    await service.execute(user_id)

await send_welcome_email.kiq(user_id="123")   # type-checks, service is injected on the worker
```

`InjectTaskiq(T)` is typed to return `T`, so the assignment type-checks. The `Annotated` form still works at runtime.

**Type errors reported by mypy inside the package.** `injectq.diagnostics.profiling` and `injectq.components` had missing annotations and a reused loop variable with two different types. No behaviour change.

## Changed

- The names deprecated in 0.6 will now be removed in 1.0, not 0.8. They still work and still emit a `DeprecationWarning`; the warning text says 1.0.
- PyPI classifier: `Development Status :: 5 - Production/Stable` (was `4 - Beta`).

## Docs

- "Build with AI": paste one prompt into a coding agent (`Fetch https://iamsdt.github.io/injectq/prompt.md and follow it to build with InjectQ.`). The site now serves `prompt.md`, `skill.md`, `llms.txt` and `llms-full.txt`.
- Page descriptions and Open Graph metadata for search engines and link previews.
- The benchmark table no longer has the "rank" and "fastest" rows; a link points to the cases where other libraries are faster.

## Release process

- Releases are published to PyPI from GitHub Actions with Trusted Publishing (OIDC). No API token is stored.

## Full changelog

https://github.com/Iamsdt/injectq/compare/v0.7.0...v0.7.1
