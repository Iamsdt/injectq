"""A current container and a request scope for each Click or Typer command."""

from __future__ import annotations

import functools
import inspect
from importlib.util import find_spec
from typing import TYPE_CHECKING, ParamSpec, TypeVar

from injectq.decorators import Inject

from ._common import require


if TYPE_CHECKING:
    from collections.abc import Callable

    from injectq.core.container import InjectQ


P = ParamSpec("P")
R = TypeVar("R")


def inject_command(container: InjectQ) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Wrap a synchronous CLI callback in its own request scope.

    Place this below the framework's command decorator and above `@inject`.
    For Typer, use an explicit `Inject[Service]` default on service parameters:
    these are left to `@inject`, not exposed as CLI options.
    """
    # Newer Typer releases vendor Click, so a Typer-only install is sufficient.
    if find_spec("click") is None and find_spec("typer") is not None:
        require("typer", "typer", "inject_command")
    else:
        require("click", "click", "inject_command")

    def decorate(callback: Callable[P, R]) -> Callable[P, R]:
        if inspect.iscoroutinefunction(callback) or inspect.isasyncgenfunction(
            callback
        ):
            msg = (
                "inject_command needs a sync callback; use @inject and "
                "container.async_scope for async work"
            )
            raise TypeError(msg)

        @functools.wraps(callback)
        def command(*args: P.args, **kwargs: P.kwargs) -> R:
            with container.context(), container.scope("request"):
                return callback(*args, **kwargs)

        signature = inspect.signature(callback)
        visible = signature.replace(
            parameters=[
                p
                for p in signature.parameters.values()
                if not isinstance(p.default, Inject)
            ]
        )
        command.__signature__ = visible  # type: ignore[attr-defined]
        # Typer calls get_type_hints as well as signature. Do not ask it to
        # resolve hidden service types (e.g. a local class in an app factory).
        command.__annotations__ = {
            name: hint
            for name, hint in command.__annotations__.items()
            if name == "return" or name in visible.parameters
        }
        return command

    return decorate
