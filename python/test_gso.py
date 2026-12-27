import math
import unittest
from gso import Options, Random, direction, optimize
from objectives import OBJECTIVES, sphere


class OptimizerTests(unittest.TestCase):
    def test_random_stream(self):
        rng = Random(42)
        self.assertEqual([int(rng.uniform()*4294967296) for _ in range(4)],
                         [1083814273, 378494188, 2479403867, 955863294])

    def test_spherical_direction(self):
        self.assertAlmostEqual(sum(v*v for v in direction([0.3, 1.2, -0.8])), 1)
        self.assertEqual(direction([0]), [1, 0])

    def test_results_and_work(self):
        for producers in (1, 2, 12):
            with self.subTest(producers=producers):
                o = Options(popsize=12, niterations=20, nproducers=producers)
                r = optimize(sphere, [10]*3, [-10]*3, o)
                self.assertEqual(r.evaluations, 12+20*(12+2*producers))
                self.assertEqual(r.iterations, 20)
                self.assertEqual(r.fitness, sorted(r.fitness))
                for x, score in zip(r.population, r.fitness):
                    self.assertEqual(len(x), 3)
                    self.assertTrue(all(-10 <= v <= 10 for v in x))
                    self.assertEqual(sphere(x), score)
                self.assertEqual(r, optimize(sphere, [10]*3, [-10]*3, o))

    def test_convergence(self):
        r = optimize(sphere, [10]*3, [-10]*3, Options(niterations=300))
        self.assertLess(r.fitness[0], 1e-6)

    def test_no_iterations_and_early_stop(self):
        r = optimize(sphere, [10]*2, [-10]*2, Options(niterations=0))
        self.assertEqual((r.iterations, r.evaluations), (0, 48))
        o = Options(popsize=12, niterations=100, stall=4, error=0.01)
        r = optimize(lambda _: 3.0, [10]*2, [-10]*2, o)
        self.assertEqual(r.iterations, 4)
        self.assertEqual(r.evaluations, 12+4*14)

    def test_invalid_inputs(self):
        for upper, lower in (([1], [0]), ([1, 1], [0]), ([1, 1], [2, 0]), ([math.inf, 1], [0, 0])):
            with self.assertRaises(ValueError):
                optimize(sphere, upper, lower)
        for o in (Options(nproducers=0), Options(nscroungers=1.2), Options(stall=1),
                  Options(niterations=-1), Options(lmax=math.nan)):
            with self.assertRaises(ValueError):
                optimize(sphere, [1, 1], [0, 0], o)
        with self.assertRaises(ValueError):
            optimize(lambda _: math.nan, [1, 1], [0, 0])

    def test_objective_minima(self):
        for name in ("sphere", "rosenbrock", "rastrigin", "ackley"):
            f, _, _ = OBJECTIVES[name]
            point = [1.0]*3 if name == "rosenbrock" else [0.0]*3
            self.assertAlmostEqual(f(point), 0, places=12)


if __name__ == "__main__":
    unittest.main()
