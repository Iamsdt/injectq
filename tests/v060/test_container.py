"""Container / registry regressions (plan 1.2 'Container / registry')."""

from __future__ import annotations

import sys
import threading
import time
from abc import ABC, abstractmethod
from contextvars import Context

import pytest

from injectq import ContainerContext, InjectQ
from injectq.utils import (
    BindingError,
    CircularDependencyError,
    DependencyNotFoundError,
    InjectionError,
)


class Plain:
    """No __init__ at all."""


class Dep:
    pass


class Iface(ABC):
    @abstractmethod
    def run(self) -> None: ...


class NeedsIface:
    def __init__(self, i: Iface) -> None:
        self.i = i


class Wraps:
    def __init__(self, n: NeedsIface) -> None:
        self.n = n


class OuterWithDefault:
    def __init__(self, w: Wraps = None) -> None:  # type: ignore[assignment]
        self.w = w


class Cyc1:
    def __init__(self, other: Cyc2) -> None:
        self.other = other


class Cyc2:
    def __init__(self, other: Cyc1) -> None:
        self.other = other


class Defaulted:
    def __init__(self, retries: int = 3, name: str = "x") -> None:
        self.retries = retries


class Ambiguous:
    """Truthiness raises, like a numpy array or DataFrame."""

    def __bool__(self) -> bool:
        msg = "truth value is ambiguous"
        raise ValueError(msg)


class Service:
    pass


def make_service_factory(dep: Dep, user_id: str) -> tuple[Dep, str]:
    return dep, user_id


# --- auto-resolve ------------------------------------------------------------


def test_auto_resolve_class_without_init():
    c = InjectQ()
    assert isinstance(c.get(Plain), Plain)


# --- override ----------------------------------------------------------------


def test_override_applies_to_factory_bound_key():
    c = InjectQ()
    c.bind_factory("k", lambda: "real")
    with c.override("k", "fake"):
        assert c.get("k") == "fake"
    assert c.get("k") == "real"


def test_override_keeps_unrelated_singletons():
    c = InjectQ()
    c.bind(Dep, Dep, scope="singleton")
    c.bind(Service, Service, scope="singleton")
    dep_before = c.get(Dep)
    with c.override(Service, "fake"):
        assert c.get(Dep) is dep_before
    assert c.get(Dep) is dep_before


def test_override_restores_original_singleton_instance():
    c = InjectQ()
    c.bind(Service, Service, scope="singleton")
    original = c.get(Service)
    with c.override(Service, "fake"):
        assert c.get(Service) == "fake"
    assert c.get(Service) is original


def test_override_is_not_seen_by_other_threads():
    c = InjectQ()
    c.bind(Service, Service, scope="singleton")
    seen = []
    with c.override(Service, "fake"):
        t = threading.Thread(
            target=Context().run, args=(lambda: seen.append(c.get(Service)),)
        )
        t.start()
        t.join()
    assert seen
    assert seen[0] != "fake"


def test_override_leaves_no_concrete_registrations():
    c = InjectQ()
    c.bind(Service, Service)
    assert Dep not in c
    with c.override(Service, Dep()):
        pass
    assert Dep not in c


def test_override_with_allow_override_false():
    c = InjectQ(allow_override=False)
    c.bind(Service, Service)
    with c.override(Service, "fake"):
        assert c.get(Service) == "fake"
    assert isinstance(c.get(Service), Service)


def test_test_mode_wins_over_active_context_container():
    outer = InjectQ()
    with ContainerContext.use(outer), InjectQ.test_mode() as test_c:
        assert InjectQ.get_instance() is test_c


# --- registry ----------------------------------------------------------------


def test_later_bind_wins_over_earlier_factory():
    c = InjectQ()
    c.bind_factory(Service, lambda: "from-factory")
    c.bind(Service, Dep)
    assert isinstance(c.get(Service), Dep)


def test_later_factory_wins_over_earlier_bind():
    """Guard: this direction already works."""
    c = InjectQ()
    c.bind(Service, Dep)
    c.bind_factory(Service, lambda: "from-factory")
    assert c.get(Service) == "from-factory"


def test_get_instance_is_race_free():
    n_threads, rounds = 16, 50
    old_interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)  # make the check-then-set window easy to hit
    try:
        _race_rounds(n_threads, rounds)
    finally:
        sys.setswitchinterval(old_interval)


def _race_rounds(n_threads: int, rounds: int) -> None:
    for _ in range(rounds):
        InjectQ.reset_instance()
        barrier = threading.Barrier(n_threads)
        got: list[InjectQ] = []
        lock = threading.Lock()

        def work() -> None:
            barrier.wait(timeout=5)
            inst = InjectQ.get_instance()
            with lock:
                got.append(inst)

        threads = [threading.Thread(target=work) for _ in range(n_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert len({id(i) for i in got}) == 1


def test_bind_instance_with_ambiguous_truthiness():
    c = InjectQ()
    inst = Ambiguous()
    c.bind_instance("arr", inst)
    assert c.get("arr") is inst


def test_setitem_with_ambiguous_truthiness():
    c = InjectQ()
    inst = Ambiguous()
    c["arr"] = inst
    assert c["arr"] is inst


def test_invoke_with_postponed_annotations():
    c = InjectQ()
    c.bind(Dep, Dep)
    c.bind_factory("svc", make_service_factory)
    dep, uid = c.invoke("svc", user_id="u1")
    assert isinstance(dep, Dep)
    assert uid == "u1"


async def test_ainvoke_with_postponed_annotations():
    c = InjectQ()
    c.bind(Dep, Dep)
    c.bind_factory("svc", make_service_factory)
    dep, uid = await c.ainvoke("svc", user_id="u1")
    assert isinstance(dep, Dep)
    assert uid == "u1"


def test_module_binder_bind_without_implementation():
    class M:
        def configure(self, binder) -> None:
            binder.bind(Service)

    c = InjectQ()
    c.install_module(M())
    assert isinstance(c.get(Service), Service)


# --- defaults / missing nested dependencies -----------------------------------


def test_outer_default_does_not_hide_missing_nested_dependency():
    # Wraps is bound, so it is built (an unbound type with a default gets the
    # default); its missing Iface must still raise, not fall back to None.
    c = InjectQ()
    c.bind(Wraps, Wraps)
    with pytest.raises(DependencyNotFoundError):
        c.get(OuterWithDefault)


def test_try_get_does_not_hide_missing_nested_dependency():
    c = InjectQ()
    with pytest.raises(DependencyNotFoundError):
        c.try_get(Wraps, "fallback")


def test_try_get_returns_default_for_unknown_key():
    """Guard: the key itself missing still returns the default."""
    c = InjectQ()
    assert c.try_get("nope", "fallback") == "fallback"


# --- validate() / compile() ---------------------------------------------------


def test_validate_accepts_defaulted_params():
    c = InjectQ()
    c.bind(Defaulted, Defaulted)
    c.validate()


def test_validate_accepts_allow_none_binding():
    c = InjectQ()
    c.bind("maybe", None, allow_none=True)
    c.validate()


def test_validate_detects_cycles():
    c = InjectQ()
    c.bind(Cyc1, Cyc1)
    c.bind(Cyc2, Cyc2)
    with pytest.raises((CircularDependencyError, InjectionError)):
        c.validate()


def test_validate_defers_factory_with_unresolvable_param():
    c = InjectQ()

    def factory(i: Iface) -> Service:
        return Service()

    c.bind_factory(Service, factory)
    c.validate()
    with pytest.raises((DependencyNotFoundError, InjectionError)):
        c.get(Service)


def test_compile_raises_on_unresolvable_dependency():
    c = InjectQ()
    c.bind(NeedsIface, NeedsIface)
    with pytest.raises((DependencyNotFoundError, InjectionError)):
        c.compile()


class SlowSingleton:
    created = 0

    def __init__(self) -> None:
        SlowSingleton.created += 1
        time.sleep(0.01)


def test_sixteen_thread_singleton_race_creates_exactly_one_instance():
    SlowSingleton.created = 0
    c = InjectQ()
    c.bind(SlowSingleton, SlowSingleton, scope="singleton")
    barrier = threading.Barrier(16)
    got: list[SlowSingleton] = []
    lock = threading.Lock()

    def work() -> None:
        barrier.wait(timeout=5)
        inst = c.get(SlowSingleton)
        with lock:
            got.append(inst)

    threads = [threading.Thread(target=work) for _ in range(16)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(got) == 16
    assert len({id(i) for i in got}) == 1
    assert SlowSingleton.created == 1


def test_dispatch_cache_tracks_instance_rebind_and_singleton_clear():
    c = InjectQ()
    a, b = object(), object()
    c.bind_instance("k", a)
    assert c.get("k") is a
    # Rebinding an instance before any resolver is compiled must refresh dispatch.
    c.bind_instance("k", b)
    assert c.get("k") is b

    c.bind(Service, Service, scope="singleton")
    s1 = c.get(Service)
    assert c.get(Service) is s1
    c.clear_scope("singleton")
    s2 = c.get(Service)
    assert s2 is not s1
    assert c._scope_manager.evict_singleton(Service, s2)  # noqa: SLF001
    s3 = c.get(Service)
    assert s3 is not s2


def test_dispatch_cache_handles_none_and_transient_promotion():
    c = InjectQ()
    c.bind_instance("none", None, allow_none=True)
    assert c.get("none") is None
    assert c.get("none") is None

    c.bind(Service, Service, scope="transient")
    first = c.get(Service)
    second = c.get(Service)
    third = c.get(Service)
    assert first is not second
    assert second is not third
    # After promotion, _dispatch should point straight to the generated resolver.
    thunk = c._dispatch[Service]  # noqa: SLF001
    assert thunk.fn is c._resolver.sync[Service]  # noqa: SLF001


def test_dispatch_cache_rebind_singleton_to_transient():
    c = InjectQ()
    c.bind(Service, Service, scope="singleton")
    s1 = c.get(Service)
    assert c.get(Service) is s1
    c.bind(Service, Service, scope="transient")
    t1 = c.get(Service)
    t2 = c.get(Service)
    assert t1 is not s1
    assert t1 is not t2


def test_dispatch_cache_factory_clearing_singleton_does_not_cache_stale():
    c = InjectQ()
    c.bind(Dep, Dep, scope="singleton")
    d1 = c.get(Dep)

    def make() -> Service:
        c.clear_scope("singleton")
        return Service()

    c.bind_factory(Service, make, scope="singleton")
    s1 = c.get(Service)
    # Dep was cleared inside make(), so dispatch must not return d1.
    d2 = c.get(Dep)
    assert d2 is not d1
    # Service itself was stored in _singletons after make() returned.
    assert c.get(Service) is s1


class _HookedDict(dict):
    """Dict subclass invoking a one-shot hook after ``get()`` returns."""

    def __init__(self, initial, hook) -> None:
        super().__init__(initial)
        self._hook = hook

    def get(self, key, default=None) -> object:
        value = super().get(key, default)
        if self._hook is not None:
            hook, self._hook = self._hook, None
            hook()
        return value


def _install_cache_hook(c: InjectQ, hook) -> None:
    hooked = _HookedDict(c._cache, hook)  # noqa: SLF001
    c._cache = hooked  # noqa: SLF001
    c._scope_manager._singletons = hooked  # noqa: SLF001
    c._singletons = hooked  # noqa: SLF001


def test_dispatch_race_clear_scope_during_singleton_get_on_empty_map():
    c = InjectQ()
    c.bind(Service, Service, scope="singleton")
    c._scope_manager._singletons[Service] = first = Service()  # noqa: SLF001
    # Ensure _dispatch is empty when _get_miss reads the singleton.
    assert not c._dispatch  # noqa: SLF001

    _install_cache_hook(c, lambda: c.clear_scope("singleton"))
    got1 = c.get(Service)
    assert got1 is first
    assert Service not in c._dispatch  # noqa: SLF001
    # Because the map was cleared before _get_miss stored `first`, the next
    # get() must re-create Service instead of returning the cleared instance.
    got2 = c.get(Service)
    assert got2 is not first


def test_dispatch_race_evict_singleton_during_singleton_get_on_empty_map():
    c = InjectQ()
    c.bind(Service, Service, scope="singleton")
    c._scope_manager._singletons[Service] = first = Service()  # noqa: SLF001
    assert not c._dispatch  # noqa: SLF001

    _install_cache_hook(c, lambda: c._scope_manager.evict_singleton(Service))  # noqa: SLF001
    got1 = c.get(Service)
    assert got1 is first
    got2 = c.get(Service)
    assert got2 is not first


def test_dispatch_race_rebind_during_instance_get_on_empty_map():
    c = InjectQ()
    old, new = object(), object()
    c.bind_instance("k", old)
    assert not c._dispatch  # noqa: SLF001

    _install_cache_hook(c, lambda: c.bind_instance("k", new))
    assert c.get("k") is old
    assert c.get("k") is new


def test_dispatch_race_rebind_during_non_singleton_factory_on_empty_map():
    c = InjectQ()
    calls: list[str] = []

    def make_v2() -> str:
        calls.append("v2")
        return "v2"

    def make_v1() -> str:
        calls.append("v1")
        c.bind_factory("k", make_v2, scope="transient")
        return "v1"

    c.bind_factory("k", make_v1, scope="transient")
    assert not c._dispatch  # noqa: SLF001
    assert c.get("k") == "v1"
    assert c.get("k") == "v2"
    assert calls == ["v1", "v2"]


def test_dispatch_race_clear_during_non_singleton_factory_on_empty_map():
    c = InjectQ()
    calls = 0

    def make() -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            # Simulates a clear/invalidation landing during fn() while
            # _dispatch is still empty; the stale thunk must not be stored.
            c.clear_scope("singleton")
            return "first"
        return "second"

    c.bind_factory("k", make, scope="transient")
    assert not c._dispatch  # noqa: SLF001
    assert c.get("k") == "first"
    # _dispatch must not have cached the stale pre-clear thunk.
    assert "k" not in c._dispatch  # noqa: SLF001
    assert c.get("k") == "second"


def test_dispatch_cache_handles_proxy_with_raising_dunder_class():
    class UnboundProxy:
        @property
        def __class__(self) -> type:  # type: ignore[override]
            msg = "proxy is unbound"
            raise RuntimeError(msg)

    c = InjectQ()
    proxy = UnboundProxy()
    c.bind_instance("proxy", proxy)
    assert c.get("proxy") is proxy
    # Second call hits _dispatch directly and must not read proxy.__class__.
    assert c.get("proxy") is proxy


class _StoreHookedDict(dict):
    """Dispatch map that runs a one-shot hook just before an entry is stored."""

    def __init__(self, hook) -> None:
        super().__init__()
        self._hook = hook

    def __setitem__(self, key, value) -> None:
        if self._hook is not None:
            hook, self._hook = self._hook, None
            hook()
        super().__setitem__(key, value)


def test_dispatch_race_rebind_between_version_check_and_store():
    # The invalidation lands after _get_miss checked the version but before it
    # wrote the entry, while the map is still empty (so it is not replaced).
    c = InjectQ()
    a, b = object(), object()
    c.bind_instance("k", a)
    assert not c._dispatch  # noqa: SLF001
    hooked = _StoreHookedDict(lambda: c.bind_instance("k", b))
    c._dispatch = hooked  # noqa: SLF001
    c._resolver._dispatch = hooked  # noqa: SLF001

    assert c.get("k") is a  # read before the rebind: the old value is fine here
    assert "k" not in c._dispatch  # noqa: SLF001
    assert c.get("k") is b
    assert c.get("k") is b
