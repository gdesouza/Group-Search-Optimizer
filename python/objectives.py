"""Objectives from examples/; the default comparison uses four scalable cases."""
import math
from gso import total


def sphere(x):
    return total(v*v for v in x)


def rosenbrock(x):
    value = 0.0
    for i in range(len(x)-1):
        a, b = x[i]*x[i]-x[i+1], x[i]-1
        value += 100*a*a+b*b
    return value


def rastrigin(x):
    return total(v*v-10*math.cos(2*math.pi*v)+10 for v in x)


def ackley(x):
    return (20-20*math.exp(-0.2*math.sqrt(total(v*v for v in x)/len(x)))
            -math.exp(total(math.cos(2*math.pi*v) for v in x)/len(x))+math.exp(1))


OBJECTIVES = {"sphere": (sphere, -100.0, 100.0),
              "rosenbrock": (rosenbrock, -30.0, 30.0),
              "rastrigin": (rastrigin, -5.12, 5.12),
              "ackley": (ackley, -32.0, 32.0)}


def schwefel222(x):
    product = 1.0
    for v in x:
        product *= abs(v)
    return total(abs(v) for v in x)+product


def weighted_sphere(x):
    # Preserve f3.m: sum of squared entries of every prefix, NOT squared prefix sums.
    value = 0.0
    for i in range(len(x)):
        for j in range(i+1):
            value += x[j]*x[j]
    return value


def foxholes(x):
    value = 0.0
    grid = (-32.0, -16.0, 0.0, 16.0, 32.0)
    for j in range(25):
        a, b = x[0]-grid[j%5], x[1]-grid[j//5]
        a2, b2 = a*a, b*b
        value += 1/(j+1+a2*a2*a2+b2*b2*b2)
    return 1/(value+0.002)


def six_hump_camel(x):
    a, b = x[0], x[1]
    a2, b2 = a*a, b*b
    return 4*a2-2.1*a2*a2+(1/3)*a2*a2*a2+a*b-4*b2+4*b2*b2


def branin(x):
    a, b = x[0], x[1]
    value = b-(5.1/(4*math.pi*math.pi))*a*a+(5/math.pi)*a-6
    return value*value+10*(1-1/(8*math.pi))*math.cos(a)+10


def goldstein_price(x):
    a, b = x[0], x[1]
    c1, c3 = a+b+1, 2*a-3*b
    c2 = 19-14*a+3*a*a-14*b+6*a*b+3*b*b
    c4 = 18-32*a+12*a*a+48*b-36*a*b+27*b*b
    return (1+c1*c1*c2)*(30+c3*c3*c4)


def griewank(x):
    product = 1.0
    for i,v in enumerate(x):
        product *= math.cos(v/math.sqrt(i+1))
    return total(v*v for v in x)/4000-product+1


OBJECTIVES.update({
    "schwefel222": (schwefel222, -10.0, 10.0),
    "weighted_sphere": (weighted_sphere, -100.0, 100.0),
    "max_abs": (lambda x: max(abs(v) for v in x), -100.0, 100.0),
    "shifted_sphere": (lambda x: total((v+0.5)*(v+0.5) for v in x), -100.0, 100.0),
    "schwefel": (lambda x: -total(v*math.sin(math.sqrt(abs(v))) for v in x), -500.0, 500.0),
    "griewank": (griewank, -600.0, 600.0),
    "foxholes": (foxholes, -65536.0, 65536.0),
    "six_hump_camel": (six_hump_camel, -5.0, 5.0),
    "branin": (branin, 0.0, 15.0),
    "goldstein_price": (goldstein_price, -2.0, 2.0),
})
TWO_DIMENSIONAL = {"foxholes", "six_hump_camel", "branin", "goldstein_price"}


def bounds(name, dim):
    if name in TWO_DIMENSIONAL and dim != 2:
        raise ValueError(f"{name} requires two dimensions")
    if name == "branin":
        return [-5.0, 0.0], [10.0, 15.0]
    _, low, high = OBJECTIVES[name]
    return [low]*dim, [high]*dim
