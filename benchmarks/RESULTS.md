# Recorded benchmark

A sample run on the selected Cloud machine. These measurements describe the direct scalar ports, not universal language rankings.

Recorded: 2026-12-27T22:20:36.559238+00:00. CPU: AMD EPYC 9V74 80-Core Processor; 5 logical CPUs visible. Each optimizer runs on one thread; normal runtime/GC activity remains enabled.

Toolchains: go version go1.27.5 linux/amd64; rustc 1.100.1 (20ddd0171 2026-11-25); Python 3.12.14.

Workload: 30 dimensions, 48 members, 1,000 iterations, one producer, five measured seeds (42–46), one warmup per language/objective. Each measured run performs 50,048 objective evaluations. Build time and process startup are excluded.

| Objective | Python median (s) | Go median (s) | Rust median (s) | Go speedup | Rust speedup | Mean best fitness |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sphere | 0.961425 | 0.063549 | 0.072943 | 15.13× | 13.18× | 0.00069106703 |
| rosenbrock | 1.046888 | 0.063598 | 0.070727 | 16.46× | 14.80× | 76.145691 |
| rastrigin | 1.131046 | 0.080155 | 0.088970 | 14.11× | 12.71× | 10.94954 |
| ackley | 1.140760 | 0.083694 | 0.089542 | 13.63× | 12.74× | 0.010980418 |

Mean best fitness agrees across languages to the displayed precision. This is a fixed-work comparison, not a claim that all objectives reached their global minimum. Rosenbrock in particular remains above its optimum at this budget. Shared-host noise and floating-point library differences limit stronger conclusions.

The [raw runs](baseline/raw.json), [summary with fitness dispersion](baseline/summary.csv), and [metadata with source hashes](baseline/metadata.json) preserve the evidence. The Git revision identifies the starting repository commit; source hashes identify the uncommitted port implementations used for this run.

Reproduce from the repository root, with the toolchains on `PATH`:

```sh
python3 benchmarks/check.py
python3 benchmarks/run.py
```

See [PORTS.md](../PORTS.md) for parameters, source differences, objective coverage, and interpretation.
