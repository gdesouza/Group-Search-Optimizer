#!/usr/bin/env python3
"""Build and compare the three dependency-free GSO implementations."""
import argparse
import csv
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FUNCTIONS = ("sphere", "rosenbrock", "rastrigin", "ackley", "schwefel222",
             "weighted_sphere", "max_abs", "shifted_sphere", "schwefel", "griewank",
             "foxholes", "six_hump_camel", "branin", "goldstein_price")
TWO_DIMENSIONAL = {"foxholes", "six_hump_camel", "branin", "goldstein_price"}


def execute(command, cwd=ROOT, env=None):
    return subprocess.run([str(v) for v in command], cwd=cwd, env=env,
                          text=True, capture_output=True, check=True).stdout


def build():
    directory = ROOT / ".build"
    directory.mkdir(exist_ok=True)
    env = os.environ.copy()
    env.setdefault("GOCACHE", str(directory / "go-cache"))
    env.setdefault("GOMODCACHE", str(directory / "go-mod-cache"))
    env.setdefault("CARGO_HOME", str(directory / "cargo-home"))
    go, cargo, rustc = (shutil.which(tool) for tool in ("go", "cargo", "rustc"))
    if not all((go, cargo, rustc)):
        raise RuntimeError("Go and Rust toolchains must be on PATH; see PORTS.md")
    versions = {"go": execute([go, "version"], env=env).strip(),
                "rust": execute([rustc, "--version"], env=env).strip(),
                "python": sys.version}
    execute([go, "build", "-o", directory / "gso-go", "./cmd/bench"], cwd=ROOT/"go", env=env)
    execute([cargo, "build", "--release", "--locked", "--offline"], cwd=ROOT/"rust", env=env)
    return versions


def commands():
    return {"python": [sys.executable, str(ROOT/"python/bench.py")],
            "go": [str(ROOT/".build/gso-go")],
            "rust": [str(ROOT/"rust/target/release/gso-bench")]}


def source_hashes():
    paths = [ROOT/"go/go.mod", ROOT/"rust/Cargo.toml", ROOT/"rust/Cargo.lock",
             Path(__file__).resolve()]
    for folder, pattern in (("python", "*.py"), ("go/gso", "*.go"),
                            ("go/cmd/bench", "*.go"), ("rust/src", "*.rs")):
        paths.extend((ROOT/folder).glob(pattern))
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def sample(language, function, dim, iterations, population, seed, runs, warmups, producers):
    command = commands()[language] + list(map(str, (function, dim, iterations, population,
                                                    seed, runs, warmups, producers)))
    output = execute(command)
    rows = [json.loads(line) for line in output.splitlines()]
    if len(rows) != runs:
        raise RuntimeError(f"{language}: expected {runs} measured runs, got {len(rows)}")
    for i, row in enumerate(rows):
        expected = {"language": language, "objective": function, "dimensions": dim,
                    "population": population, "seed": (seed+i)&0xFFFFFFFF,
                    "run": i, "iterations": iterations,
                    "evaluations": population + iterations*(population+2*producers)}
        if any(row.get(k) != value for k, value in expected.items()):
            raise RuntimeError(f"{language}: unexpected workload: {row}")
        if (not math.isfinite(row["best_fitness"]) or not math.isfinite(row["seconds"])
                or row["seconds"] <= 0 or len(row["best_position"]) != dim
                or not all(math.isfinite(v) for v in row["best_position"])):
            raise RuntimeError(f"{language}: invalid benchmark result")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--functions", nargs="+", choices=FUNCTIONS,
                        default=["sphere", "rosenbrock", "rastrigin", "ackley"])
    parser.add_argument("--dimensions", type=int, default=30)
    parser.add_argument("--iterations", type=int, default=1000)
    parser.add_argument("--population", type=int, default=48)
    parser.add_argument("--producers", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--output", type=Path, default=ROOT/"benchmarks/results")
    args = parser.parse_args()
    if (args.dimensions < 2 or args.iterations < 0 or args.population < 2
            or not 1 <= args.producers <= args.population or not 0 <= args.seed <= 0xFFFFFFFF
            or args.runs < 1 or args.warmups < 0):
        parser.error("invalid dimensions, iterations, population, producers, seed, runs, or warmups")
    if args.dimensions != 2 and any(f in TWO_DIMENSIONAL for f in args.functions):
        parser.error("foxholes, six_hump_camel, branin, and goldstein_price require --dimensions 2")
    versions = build()
    rows, schedule = [], []
    # Fixed order randomization reduces systematic language-order bias; no parallel timing.
    order_rng = random.Random(args.seed)
    for function in args.functions:
        languages = list(commands())
        order_rng.shuffle(languages)
        for language in languages:
            print(f"Running {function}: {language}", file=sys.stderr, flush=True)
            schedule.append([function, language])
            rows.extend(sample(language, function, args.dimensions, args.iterations,
                               args.population, args.seed, args.runs, args.warmups, args.producers))
    summaries = []
    for function in args.functions:
        baseline = statistics.median(r["seconds"] for r in rows
                                     if r["objective"] == function and r["language"] == "python")
        for language in commands():
            group = [r for r in rows if r["objective"] == function and r["language"] == language]
            times = [r["seconds"] for r in group]
            med = statistics.median(times)
            summaries.append(dict(objective=function, language=language, runs=len(group),
                                  median_seconds=med, min_seconds=min(times), max_seconds=max(times),
                                  speedup_vs_python=baseline/med,
                                  mean_best_fitness=statistics.mean(r["best_fitness"] for r in group),
                                  stddev_best_fitness=statistics.stdev(r["best_fitness"] for r in group) if len(group)>1 else 0.0,
                                  min_best_fitness=min(r["best_fitness"] for r in group),
                                  max_best_fitness=max(r["best_fitness"] for r in group),
                                  median_evaluations_per_second=group[0]["evaluations"]/med))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output/"raw.json").write_text(json.dumps(rows, indent=2, allow_nan=False)+"\n")
    cpu = platform.processor()
    if not cpu and Path("/proc/cpuinfo").exists():
        cpu = next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                    if line.startswith("model name")), "unknown")
    metadata = dict(timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    platform=platform.platform(), machine=platform.machine(),
                    cpu=cpu, logical_cpus=os.cpu_count(), versions=versions,
                    source_sha256=source_hashes(),
                    parameters={k: v for k,v in vars(args).items() if k != "output"},
                    schedule=schedule, timing="optimizer wall time; sequential processes; build/startup/JSON excluded",
                    git_revision=execute(["git", "rev-parse", "HEAD"]).strip(),
                    git_status=execute(["git", "status", "--porcelain"]).splitlines())
    (args.output/"metadata.json").write_text(json.dumps(metadata, indent=2)+"\n")
    with (args.output/"summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    print("objective    language  median seconds  speedup vs Python  mean best fitness")
    for row in summaries:
        print(f"{row['objective']:<12} {row['language']:<8} {row['median_seconds']:>14.6f}"
              f" {row['speedup_vs_python']:>17.2f}x {row['mean_best_fitness']:>18.8g}")
    print(f"Results: {args.output.resolve()}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        print(error.stderr, file=sys.stderr)
        sys.exit(error.returncode)
    except RuntimeError as error:
        sys.exit(str(error))
