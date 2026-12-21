| Scenario (µs/op, median; × = relative to hand-written) | injectq | aioinject | dependency-injector | dishka | diwire | inject | injector | kink | lagom | punq | rodi | svcs | that-depends | wireup | hand-written |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 cached singleton | 0.066 (3.3x) | 0.309 (15x) | **0.026** (1.3x) | 0.334 (17x) | 0.435 (22x) | 0.181 (9.0x) | 1.586 (79x) | 0.164 (8.2x) | 0.172 (8.6x) | 1.389 (69x) | 0.340 (17x) | 0.201 (10.0x) | 0.073 (3.6x) | 0.102 (5.1x) | 0.020 |
| S2 transient chain (3 deep) | **0.278** (1.5x) | 0.930 (5.2x) | 0.697 (3.9x) | 0.606 (3.4x) | 0.873 (4.9x) | 5.866 (33x) | 51.8 (288x) | 4.542 (25x) | 6.137 (34x) | 50.2 (279x) | 0.924 (5.1x) | 2.758 (15x) | 1.105 (6.1x) | 0.560 (3.1x) | 0.180 |
| S3 wide graph (5 transients, 5 singletons) | **0.505** (1.3x) | 2.006 (5.3x) | 1.967 (5.2x) | 1.250 (3.3x) | 1.175 (3.1x) | 16.1 (42x) | 116 (304x) | 16.2 (43x) | 14.2 (37x) | 119 (313x) | 2.249 (5.9x) | 9.410 (25x) | 4.082 (11x) | 1.695 (4.4x) | 0.381 |
| S4 request scope: enter, resolve, exit | **0.884** (2.3x) | 2.546 (6.5x) | n/a [1] | 1.839 (4.7x) | 5.813 (15x) | n/a [2] | 19.8 (51x) | n/a [2] | n/a [2] | n/a [3] | 0.946 (2.4x) | 2.213 (5.6x) | 27.9 (71x) | 1.171 (3.0x) | 0.392 |
| S5 injected function call (3 deps) | **0.193** (5.1x) | n/a [4] | 0.706 (19x) | 1.285 (34x) | 10.1 (266x) | 3.245 (86x) | 22.4 (592x) | 2.572 (68x) | 1.772 (47x) | n/a [5] | 1.192 (32x) | n/a [6] | 3.906 (103x) | 0.280 (7.4x) | 0.038 |
| S6 async transient chain | **0.402** (1.8x) | 1.102 (4.8x) | 36.7 (161x) | 1.131 (5.0x) | 1.114 (4.9x) | n/a [7] | n/a [8] | n/a [7] | n/a [7] | n/a [8] | n/a [9] | 3.311 (15x) | 1.693 (7.4x) | 0.713 (3.1x) | 0.227 |
| S7 build container (50 services) | 24.8 (15x) | 623 (389x) | 209 (130x) | 4,584 (2,865x) | 5,033 (3,145x) | **14.5** (9.1x) | 135 (84x) | 844 (527x) | 60.8 (38x) | 126 (79x) | 615 (385x) | 421 (263x) | 195 (122x) | 9,227 (5,767x) | 1.600 |
| S7r build container + resolve 50-deep chain | 291 (35x) | 2,477 (298x) | 319 (38x) | 9,032 (1,088x) | 47,964 (5,779x) | **112** (14x) | 1,033 (124x) | 1,140 (137x) | 991 (119x) | 924 (111x) | 651 (78x) | 471 (57x) | 220 (27x) | 8,782 (1,058x) | 8.300 |

Bold: fastest DI library in the row (hand-written excluded).

[1] n/a: no enter/exit request scope (only context-local singletons, a different mechanism).

[2] n/a: no request scope.

[3] n/a: no request scope (only transient and singleton).

[4] n/a: no generic injection decorator (per-framework `inject` only).

[5] n/a: no injection decorator.

[6] n/a: no generic injection decorator (framework integrations only).

[7] n/a: no async resolution.

[8] n/a: no async API.

[9] n/a: no async resolution (sync only).
