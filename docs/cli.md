# Inspect a container from the command line

Pass an importable Python module and the name of an `InjectQ` instance or a factory
that takes no arguments. For example, given this file in an installed application:

```python
# myapp/container.py
from injectq import InjectQ

class Mailer:
    pass

def make_container() -> InjectQ:
    container = InjectQ()
    container.bind(Mailer, Mailer)
    return container
```

```console
$ python -m injectq graph myapp.container:make_container
$ injectq graph myapp.container:make_container --format dot --output graph.dot
$ injectq validate myapp.container:make_container --strict
```

The graph defaults to Mermaid on stdout. Choose `dot`, `json` or `ascii` for
other formats, and add `--no-scopes` to omit scope labels. These commands import
your application's Python module and call the factory if you name one; use a
module you would run locally. For an uninstalled application, run
`python -m injectq` from the project root so Python can find its modules.

Validation writes each error or warning to stderr. Its exit status is 0 for a
valid container, 1 for validation errors (or warnings with `--strict`), and 2
for incorrect usage or a container that could not be loaded.
