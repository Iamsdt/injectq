---
description: "Build with InjectQ using an AI coding agent: paste one prompt into Claude Code, Codex, Copilot or Antigravity and it installs, wires and tests InjectQ."
---

# Build with InjectQ: instructions for coding agents

You were asked to build or change a Python project with InjectQ, a fast, type-safe dependency injection library (Python 3.10+, sync and async, request scopes, FastAPI/FastMCP/Taskiq integrations). Follow these steps.

## 1. Install

```bash
pip install injectq             # or: uv add injectq
pip install "injectq[fastapi]"  # extras: fastapi, taskiq, fastmcp
```

Use only the extras the project needs. If the project already uses another DI container, do not migrate it unless asked.

## 2. Read the guide first

Fetch https://10xhub.github.io/injectq/skill.md and follow it as the authoritative guide. It has the recommended structure, the API, pitfalls and limitations. Do not guess APIs from memory; names changed in 0.6 and 0.7.

For deeper reference:

- https://10xhub.github.io/injectq/llms.txt : index of every doc page
- https://10xhub.github.io/injectq/llms-full.txt : the whole documentation in one file

## 3. Recommended structure

- One `InjectQ()` container for the app, built once in one place (the composition root, e.g. a `build_container()` function called at startup).
- Bind by type: `container.bind(Repo, SqlRepo)`. Use string keys only for plain config values. Depend on abstractions.
- Constructor injection: services declare dependencies as typed `__init__` parameters. Do not call the container from inside services.
- Use `@inject(container=container)` only at boundaries (entry points, CLI commands, callbacks). For FastAPI, FastMCP or Taskiq, use `setup_fastapi` / `setup_fastmcp` / `setup_taskiq` as skill.md shows.
- Pick lifetimes deliberately: singleton (default), transient, `scoped("request")` for per-request state. Use resources for cleanup.
- Call `container.validate()` at startup so missing bindings fail fast.
- In tests, swap dependencies with `with container.override(Repo, FakeRepo()):`.

## 4. Minimal working example

```python
from injectq import InjectQ, inject

class Repo:
    def get_name(self) -> str:
        return "world"

class Greeter:
    def __init__(self, repo: Repo):
        self.repo = repo

    def greet(self) -> str:
        return f"Hello, {self.repo.get_name()}!"

def build_container() -> InjectQ:
    c = InjectQ()
    c.bind(Repo)
    c.bind(Greeter, scope="transient")
    c.validate()  # fail fast on missing dependencies
    return c

container = build_container()

@inject(container=container)
def main(greeter: Greeter) -> None:
    print(greeter.greet())

if __name__ == "__main__":
    main()
```

If anything above differs from skill.md, skill.md wins.

## 5. Verify your work

1. Run the program or app and confirm it starts and resolves its services.
2. Fix any error from `container.validate()` (missing bindings) before going further.
3. Run the project's tests. Add a test with `container.override(...)` for each new service that has an external dependency.
4. Run the project's type checker and linter if configured.

Report what you built, which scopes you chose and why, and anything in skill.md you could not follow.
