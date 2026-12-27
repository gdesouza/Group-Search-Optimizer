"""Dependency-free Group Search Optimizer, ported from matlab/libgso.

Gustavo de Souza's producer/scrounger/ranger algorithm (He et al., 2009).
See ../PORTS.md for the shared numerical and benchmarking contract.
"""

from dataclasses import dataclass
import math


def total(values):
    """Sequential binary64 addition, including on Python 3.12+ (sum changed)."""
    value = 0.0
    for term in values:
        value += term
    return value


class Random:
    """Portable 32-bit LCG with an uncached Box-Muller normal draw."""

    def __init__(self, seed):
        self.state = seed & 0xFFFFFFFF

    def uniform(self):
        self.state = (1664525 * self.state + 1013904223) & 0xFFFFFFFF
        return (self.state + 0.5) / 4294967296.0

    def normal(self):
        return math.sqrt(-2.0 * math.log(self.uniform())) * math.cos(
            2.0 * math.pi * self.uniform()
        )


@dataclass
class Options:
    popsize: int = 48
    niterations: int = 3000
    nproducers: int = 1
    nscroungers: float = 0.8
    a: float = 0.0  # zero selects round(sqrt(dim + 1))
    tmax: float = 0.0  # zero selects pi / a**2
    amax: float = 0.0  # zero selects tmax / 2
    lmax: float = 0.0  # zero selects the bounding-box diagonal
    stall: int = 10
    error: float = 0.0  # zero disables early stopping for benchmarking


@dataclass
class Result:
    population: list
    fitness: list
    iterations: int
    evaluations: int


def direction(phi):
    # Same multiplication order as the original sph2car, including the final product.
    out = []
    for j, angle in enumerate(phi):
        value = math.cos(angle)
        for q in range(j):
            value *= math.sin(phi[q])
        out.append(value)
    value = 1.0
    for angle in phi:
        value *= math.sin(angle)
    out.append(value)
    return out


def optimize(objective, upper, lower, options=None, seed=42):
    """Minimize a finite deterministic scalar objective; return sorted population.

    Bounds must have equal length >= 2. Out-of-bounds candidate coordinates
    retain the previous coordinate, matching the MATLAB implementation.
    """
    o = options if options is not None else Options()
    dim = len(upper)
    if dim < 2 or len(lower) != dim or any(
        not math.isfinite(l) or not math.isfinite(u) or l >= u
        for l, u in zip(lower, upper)
    ):
        raise ValueError("bounds must be finite, ordered, and have equal length >= 2")
    if (o.popsize < 2 or o.niterations < 0 or not 1 <= o.nproducers <= o.popsize
            or not math.isfinite(o.nscroungers) or not 0 <= o.nscroungers <= 1
            or o.stall < 2 or not math.isfinite(o.error) or o.error < 0
            or any(not math.isfinite(v) or v < 0 for v in (o.a, o.tmax, o.amax, o.lmax))):
        raise ValueError("invalid optimizer options")
    a = o.a or math.floor(math.sqrt(dim + 1) + 0.5)
    tmax = o.tmax or math.pi / (a * a)
    amax = o.amax or tmax / 2
    lmax = o.lmax or math.sqrt(total((u-l)*(u-l) for l,u in zip(lower,upper)))
    rng = Random(seed)
    evaluations = 0

    def evaluate(point):
        nonlocal evaluations
        value = objective(point)
        if not math.isfinite(value):
            raise ValueError("objective returned a non-finite value")
        evaluations += 1
        return value

    def move(point, angles, distance):
        d = direction(angles)
        candidate = [point[j] + distance*d[j] for j in range(dim)]
        return [v if lower[j] <= v <= upper[j] else point[j]
                for j, v in enumerate(candidate)]

    x = [[lower[j] + rng.uniform()*(upper[j]-lower[j]) for j in range(dim)]
         for _ in range(o.popsize)]
    phi = [[math.pi/4] * (dim-1) for _ in x]
    phi0 = [[0.0] * (dim-1) for _ in x]
    counters = [0] * o.popsize
    fit = [evaluate(point) for point in x]
    previous = set()
    window = [9999.0] * o.stall
    completed = 0
    ns = math.ceil(o.nscroungers * (o.popsize-o.nproducers))
    for iteration in range(o.niterations):
        producers = sorted(range(o.popsize), key=lambda i: (fit[i], i))[:o.nproducers]
        selected = set(producers)
        scroungers = []
        while len(scroungers) < ns:
            n = math.floor(rng.uniform() * (o.popsize-1) + 0.5)
            if n not in selected:
                selected.add(n)
                scroungers.append(n)
        rangers = [i for i in range(o.popsize) if i not in selected]
        for n in producers:
            if n in previous:
                counters[n] += 1
            r1 = rng.normal()
            r2 = [rng.uniform() for _ in range(dim-1)]
            angles = [phi[n][:], [phi[n][j]+r2[j]*tmax/2 for j in range(dim-1)],
                      [phi[n][j]-r2[j]*tmax/2 for j in range(dim-1)]]
            candidates = [move(x[n], p, r1*lmax) for p in angles]
            scores = [evaluate(p) for p in candidates]
            best = -1
            score = fit[n]
            for i in range(3):
                if scores[i] < score:
                    best, score = i, scores[i]
            if best >= 0:
                x[n], phi[n], fit[n] = candidates[best], angles[best], score
                counters[n] = 0
                phi0[n] = phi[n][:]
            elif counters[n] > 5:
                phi[n] = phi0[n][:]
                counters[n] = 0
            else:
                phi[n] = [p + rng.uniform()*amax for p in phi[n]]
        for n in scroungers:
            producer = producers[math.floor(rng.uniform()*len(producers))]
            r2 = [rng.uniform() for _ in range(dim-1)]
            r3 = [rng.uniform() for _ in range(dim)]
            x[n] = [x[n][j]+r3[j]*(x[producer][j]-x[n][j]) for j in range(dim)]
            phi[n] = [phi[n][j]+r2[j]*amax for j in range(dim-1)]
            fit[n] = evaluate(x[n])
        for n in rangers:
            r1 = rng.normal()
            phi[n] = [p+rng.uniform()*amax for p in phi[n]]
            # Original ranges by (a*r1)*D*lmax; keep that operation order.
            d = direction(phi[n])
            candidate = [x[n][j]+(a*r1)*d[j]*lmax for j in range(dim)]
            x[n] = [v if lower[j] <= v <= upper[j] else x[n][j]
                    for j,v in enumerate(candidate)]
            fit[n] = evaluate(x[n])
        previous = set(producers)
        window = window[1:] + [fit[producers[0]]]
        completed = iteration + 1
        if o.error > 0:
            mean = total(window)/len(window)
            deviation = math.sqrt(total((v-mean)*(v-mean) for v in window)/(len(window)-1))
            if deviation < o.error:
                break
    order = sorted(range(o.popsize), key=lambda i: (fit[i], i))
    return Result([x[i] for i in order], [fit[i] for i in order], completed, evaluations)
