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
