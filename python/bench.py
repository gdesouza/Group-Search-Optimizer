"""Internal benchmark CLI; use benchmarks/run.py for a complete comparison."""
import json
import sys
import time
from gso import Options, optimize
from objectives import OBJECTIVES, bounds


def main():
    if len(sys.argv) != 9:
        raise ValueError("expected: objective dimensions iterations population seed runs warmups producers")
    name = sys.argv[1]
    dim, iterations, population, seed, runs, warmups, producers = map(int, sys.argv[2:])
    if dim < 2 or iterations < 0 or population < 2 or not 0 <= seed <= 0xFFFFFFFF or runs < 1 or warmups < 0:
        raise ValueError("invalid benchmark arguments")
    objective, _, _ = OBJECTIVES[name]
    options = Options(popsize=population, niterations=iterations, nproducers=producers)
    lower, upper = bounds(name, dim)
    for i in range(-warmups, runs):
        run_seed = (seed + max(0, i)) & 0xFFFFFFFF
        start = time.perf_counter_ns()
        result = optimize(objective, upper, lower, options, run_seed)
        elapsed = (time.perf_counter_ns()-start)/1e9
        if i >= 0:
            print(json.dumps(dict(language="python", objective=name, dimensions=dim,
                                  population=population, seed=run_seed, run=i,
                                  seconds=elapsed, iterations=result.iterations,
                                  evaluations=result.evaluations, best_fitness=result.fitness[0],
                                  best_position=result.population[0]), allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError) as error:
        sys.exit(str(error))
