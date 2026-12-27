# Go, Rust, and Python ports

The original MATLAB and Octave sources remain unchanged. The new libraries port
Gustavo de Souza's producer/scrounger/ranger implementation of He, Wu, and
Saunders' Group Search Optimizer (2009). All three accept custom deterministic
scalar objective functions and return a population sorted by ascending fitness,
with iteration and objective-evaluation counts.

| Implementation | Library | Benchmark entry point | Requirements |
| --- | --- | --- | --- |
| Python | `python/gso.py` | `python/bench.py` | Python 3.10+; standard library |
| Go | `go/gso` | `go/cmd/bench` | Go 1.22+; standard library |
| Rust | `rust/src/lib.rs` | `rust/src/main.rs` | Rust/Cargo 1.70+; no dependencies |

## Run the comparison

From the repository root, with `python3`, `go`, `cargo`, and `rustc` on `PATH`:

```sh
python3 benchmarks/check.py
python3 benchmarks/run.py
```

In the prepared Cloud environment, first select the installed compiler tools:

```sh
export PATH=/workspace/tools/polyglot/bin:$PATH
```

The runner compiles Go normally and Rust with `--release --locked --offline`.
It then runs sphere, Rosenbrock, Rastrigin, and Ackley in 30 dimensions, with
48 members, 1,000 iterations, one producer, 80% scroungers among the remaining
members, five measured seeds (42–46), and one unmeasured warmup per process.

```sh
python3 benchmarks/run.py --dimensions 30 --iterations 3000 --runs 10 --seed 42
python3 benchmarks/run.py --functions sphere rastrigin --population 96 --producers 2
python3 benchmarks/run.py --dimensions 2 --functions foxholes six_hump_camel branin goldstein_price
```

Output goes to `benchmarks/results/` (ignored by Git), or to `--output PATH`:

- `raw.json`: each measured run, elapsed time, seed, best coordinates and fitness,
  completed iterations, and evaluation count.
- `summary.csv`: median/min/max times, speedup relative to Python, mean/stddev
  and min/max best fitness, and median evaluation throughput.
- `metadata.json`: tool versions, host information, workload, execution order,
  Git revision/status, and source-file SHA-256 hashes.

Timing starts immediately before optimization and stops after the result is
returned. It includes population initialization, random-number generation,
objective evaluations, role selection, allocation, and final sorting. It excludes
compilation, process startup, warmups, JSON serialization, and file I/O. Languages
run sequentially, in a seeded randomized order for each objective. Early stopping
is disabled, and the runner checks every measured evaluation count against
`population + iterations * (population + 2 * producers)`.

These are direct scalar CPU implementations, with the original spherical
conversion's quadratic operation order preserved. Python uses no NumPy or JIT;
Go's garbage collector and Rust's allocations run normally. Results compare these
implementations and their toolchains, rather than establishing universal language
speed rankings. Shared Cloud CPU load can affect timings. Compare the solution
quality columns along with speed; use more runs and an otherwise idle host for
stronger conclusions.

Each native CLI also accepts the same positional arguments:

```text
objective dimensions iterations population seed runs warmups producers
```

For example:

```sh
python3 python/bench.py sphere 30 3000 48 42 5 1 1
(cd go && go run ./cmd/bench sphere 30 3000 48 42 5 1 1)
(cd rust && cargo run --release --locked --offline -- sphere 30 3000 48 42 5 1 1)
```

Each measured run emits one JSON line. `go run` and `cargo run` are convenient
for manual execution; the comparison runner uses already-built executables.

## Library usage

Python (`PYTHONPATH=python` when running from the repository root):

```python
from gso import Options, optimize

result = optimize(lambda x: sum(v*v for v in x),
                  upper=[10.0]*3, lower=[-10.0]*3,
                  options=Options(niterations=300), seed=42)
print(result.population[0], result.fitness[0])
```

Go (from the `go/` module):

```go
import "github.com/gdesouza/Group-Search-Optimizer/go/gso"

options := gso.DefaultOptions()
options.Niterations = 300
f, _, _, _ := gso.Objective("sphere")
result, err := gso.Optimize(f, []float64{10, 10, 10},
    []float64{-10, -10, -10}, options, 42)
// Check err, then read result.Population[0] and result.Fitness[0].
```

Rust (the Cargo library name is `gso`):

```rust
use gso::{optimize, Options};

let options = Options { niterations: 300, ..Options::default() };
let result = optimize(|x| x.iter().map(|v| v*v).sum(),
    &[10.0; 3], &[-10.0; 3], &options, 42)?;
// result.population[0] and result.fitness[0] are the best member and value.
```

Bounds must have the same length (at least two), be finite, and have strictly
ordered endpoints. Objectives must be deterministic, return finite values, and
leave their input coordinates unchanged. Non-finite objective results and invalid
configuration are rejected. Zero iterations returns the evaluated initial
population. Set `error`/`Error` above zero to enable sample-standard-deviation
stall detection over `stall`/`Stall` values. Defaults are 48 members, 3,000
iterations, one producer, scrounger fraction 0.8, stall window 10, and no early stop.

Zero `a`, `tmax`, `amax`, or `lmax` selects, respectively,
`round(sqrt(dim+1))`, `pi/a²`, `tmax/2`, or the bounding-box diagonal. Other
values must be positive and finite. Go callers should start with
`DefaultOptions()`; Rust callers should use `Options::default()`.

## Numerical contract and source differences

- MATLAB is the behavioral baseline. Producer and ranger coordinates outside
  bounds retain their previous coordinate; scroungers interpolate toward a
  producer. Octave's disabled producer-bound checks are **not** reproduced.
- Initialization is row-major. Every port uses the same 32-bit LCG
  `state = (1664525*state + 1013904223) mod 2³²`, with uniform value
  `(state+0.5)/2³²`, and uncached Box–Muller normal draws. This generator makes
  language comparisons reproducible; it does not reproduce MATLAB's native RNG
  or establish the best RNG for production scientific use. Seeds are unsigned
  32-bit integers; measured seeds increment and wrap modulo 2³².
- Role selection preserves the source's rounded member-index sampling, including
  its half-width probabilities at the two endpoints. Ties sort by member index.
  Producer focus counters, the hardcoded reset threshold `>5`, random draw order,
  sequential member updates, and MATLAB's stall window are retained.
- Python sums explicitly in sequence because Python 3.12 changed built-in float
  summation. All ports use binary64 arithmetic without fast-math flags. Math
  libraries can differ in their last bits, so long stochastic trajectories need
  not be bit-identical. Report fitness distributions rather than assuming every
  language follows exactly the same trajectory for thousands of iterations.
- Defaults repair the original `gsoptions()` missing `stall` field. The MATLAB
  library returns unsorted members; all ports provide sorted members as the
  Octave version does. Cached deterministic scores avoid Octave's extra final
  reevaluation. Dead `limitspace`, unused `elitesize` in MATLAB, and verbose
  logging options are omitted. Diagnostics are returned as counts.

## Objective coverage

The benchmark names map to the actual example formulas, with shifting/loading
code commented out in the original remaining inactive:

| Source | Benchmark name | Domain per coordinate |
| --- | --- | --- |
| `f1` | `sphere` | [-100, 100] |
| `f2` | `schwefel222` | [-10, 10] |
| `f3` | `weighted_sphere` | [-100, 100] |
| `f4` | `max_abs` | [-100, 100] |
| `f5` | `rosenbrock` | [-30, 30] |
| `f6` | `shifted_sphere` | [-100, 100] |
| `f8` | `schwefel` | [-500, 500] |
| `f9` | `rastrigin` | [-5.12, 5.12] |
| `f10`/`fun10` | `ackley` | [-32, 32] |
| `f11` | `griewank` | [-600, 600] |
| `fun14` | `foxholes` | [-65536, 65536], 2D |
| `fun16` | `six_hump_camel` | [-5, 5], 2D |
| `fun17` | `branin` | [-5, 10] × [0, 15], 2D |
| `fun18` | `goldstein_price` | [-2, 2], 2D |

`f3` sums squared entries within each prefix, rather than squaring prefix sums.
`f6` has no rounding, so it is named shifted sphere rather than step.
Foxholes retains the source example's unusually wide 65536 bound.
Six-hump camel uses `fun16.m`, called by the example; the duplicate `f16.m`
has a different formula. Branin uses the conventional rectangular domain because
the original example's `U=[-5 10]`, `L=[0 15]` reverses its bounds.
The libraries' `bounds`/`Bounds` helpers supply these domains, including Branin's
asymmetric rectangle. The four 2D objectives require `--dimensions 2`.

## Validation and reference fixtures

`benchmarks/check.py` builds release benchmark executables, runs the Python,
Go, and Rust suites, then checks all three against 19 original-MATLAB fixtures.
It covers zero and nonzero iterations, multiple producers, all-producer
populations, every objective, CLI rejection, warmups, and seed wrapping. Native
tests also check bounds, sorted and consistent fitness, work counts, repeatability,
convergence, finite-value checks, spherical direction, and early stopping.

Fixtures were generated by executing the unmodified `matlab/libgso` code in
GNU Octave. Test-only `rand`, `randn`, and `randi` adapters supply the portable
stream and row-major initialization. Bounds and options match the ports. The
generator counts real calls to the original objective wrapper; its fixtures
are checked with relative/absolute tolerances of `1e-9`. Regenerate them in a
fresh Octave process, keeping these adapters off the normal development path:

```sh
octave-cli --no-init-file --quiet benchmarks/reference/generate.m
```

Octave is optional for normal development: the checked-in fixtures allow all
tests to run without MATLAB, Octave, or external packages.
