"""Regression checks for restoration of the global test container."""

import threading
from concurrent.futures import ThreadPoolExecutor
from contextvars import Context

from injectq import InjectQ
from injectq.core.context import ContainerContext


def test_nested_test_modes_restore_the_enclosing_container(monkeypatch) -> None:
    original = InjectQ()
    monkeypatch.setattr(InjectQ, "_instance", original)
    with InjectQ.test_mode() as outer:
        with InjectQ.test_mode() as inner:
            assert InjectQ.get_instance() is inner
            assert Context().run(InjectQ.get_instance) is inner
        assert InjectQ.get_instance() is outer
        assert Context().run(InjectQ.get_instance) is outer
    assert Context().run(InjectQ.get_instance) is original


def test_overlapping_test_modes_restore_global(monkeypatch) -> None:
    """A enters, B enters, A exits, B exits. Neither exited container should leak."""
    original = InjectQ()
    monkeypatch.setattr(InjectQ, "_instance", original)
    entered = threading.Event()
    release = threading.Event()

    def second() -> InjectQ:
        with InjectQ.test_mode() as inner:
            entered.set()
            assert release.wait(timeout=10)
            assert ContainerContext.get_current() is inner
            assert InjectQ.get_instance() is inner
            return inner

    with ThreadPoolExecutor(max_workers=1) as pool:
        try:
            with InjectQ.test_mode() as outer:
                task = pool.submit(Context().run, second)
                assert entered.wait(timeout=10)
                assert InjectQ.get_instance() is outer
            during_second = Context().run(InjectQ.get_instance)
        finally:
            release.set()
        inner = task.result(timeout=10)
    assert Context().run(InjectQ.get_instance) is original
    assert during_second is inner
