"""Small application imported by the CLI tests."""

from injectq import InjectQ


class Leaf:
    """A registered service."""


class NeedsNumber:
    def __init__(self, n: int) -> None:
        self.n = n


def make_container() -> InjectQ:
    result = InjectQ()
    result.bind(Leaf, Leaf, scope="singleton")
    return result


container = make_container()
invalid = InjectQ()
invalid.bind(NeedsNumber, NeedsNumber)
not_a_container = object()


def broken_factory() -> InjectQ:
    msg = "application configuration is missing"
    raise RuntimeError(msg)
