package gso

import (
	"fmt"
	"math"
)

func Objective(name string) (func([]float64) float64, float64, float64, bool) {
	switch name {
	case "schwefel222":
		return func(x []float64) float64 {
			s, p := 0.0, 1.0
			for _, v := range x {
				s += math.Abs(v)
				p *= math.Abs(v)
			}
			return s + p
		}, -10, 10, true
	case "weighted_sphere":
		return func(x []float64) float64 {
			s := 0.0
			for i := range x {
				for j := 0; j <= i; j++ {
					s += x[j] * x[j]
				}
			}
			return s
		}, -100, 100, true
	case "max_abs":
		return func(x []float64) float64 {
			s := 0.0
			for _, v := range x {
				s = math.Max(s, math.Abs(v))
			}
			return s
		}, -100, 100, true
	case "shifted_sphere":
		return func(x []float64) float64 {
			s := 0.0
			for _, v := range x {
				a := v + 0.5
				s += a * a
			}
			return s
		}, -100, 100, true
	case "schwefel":
		return func(x []float64) float64 {
			s := 0.0
			for _, v := range x {
				s += v * math.Sin(math.Sqrt(math.Abs(v)))
			}
			return -s
		}, -500, 500, true
	case "griewank":
		return func(x []float64) float64 {
			s, p := 0.0, 1.0
			for i, v := range x {
				s += v * v
				p *= math.Cos(v / math.Sqrt(float64(i+1)))
			}
			return s/4000 - p + 1
		}, -600, 600, true
	case "foxholes":
		return func(x []float64) float64 {
			s := 0.0
			grid := []float64{-32, -16, 0, 16, 32}
			for j := 0; j < 25; j++ {
				a, b := x[0]-grid[j%5], x[1]-grid[j/5]
				a2, b2 := a*a, b*b
				s += 1 / (float64(j+1) + a2*a2*a2 + b2*b2*b2)
			}
			return 1 / (s + 0.002)
		}, -65536, 65536, true
	case "six_hump_camel":
		return func(x []float64) float64 {
			a, b := x[0], x[1]
			a2, b2 := a*a, b*b
			return 4*a2 - 2.1*a2*a2 + (1.0/3)*a2*a2*a2 + a*b - 4*b2 + 4*b2*b2
		}, -5, 5, true
	case "branin":
		return func(x []float64) float64 {
			a, b := x[0], x[1]
			v := b - (5.1/(4*math.Pi*math.Pi))*a*a + (5/math.Pi)*a - 6
			return v*v + 10*(1-1/(8*math.Pi))*math.Cos(a) + 10
		}, 0, 15, true
	case "goldstein_price":
		return func(x []float64) float64 {
			a, b := x[0], x[1]
			c1, c3 := a+b+1, 2*a-3*b
			c2 := 19 - 14*a + 3*a*a - 14*b + 6*a*b + 3*b*b
			c4 := 18 - 32*a + 12*a*a + 48*b - 36*a*b + 27*b*b
			return (1 + c1*c1*c2) * (30 + c3*c3*c4)
		}, -2, 2, true
	case "sphere":
		return func(x []float64) float64 {
			s := 0.0
			for _, v := range x {
				s += v * v
			}
			return s
		}, -100, 100, true
	case "rosenbrock":
		return func(x []float64) float64 {
			s := 0.0
			for i := 0; i < len(x)-1; i++ {
				a := x[i]*x[i] - x[i+1]
				b := x[i] - 1
				s += 100*a*a + b*b
			}
			return s
		}, -30, 30, true
	case "rastrigin":
		return func(x []float64) float64 {
			s := 0.0
			for _, v := range x {
				s += v*v - 10*math.Cos(2*math.Pi*v) + 10
			}
			return s
		}, -5.12, 5.12, true
	case "ackley":
		return func(x []float64) float64 {
			s, c := 0.0, 0.0
			for _, v := range x {
				s += v * v
				c += math.Cos(2 * math.Pi * v)
			}
			d := float64(len(x))
			return 20 - 20*math.Exp(-0.2*math.Sqrt(s/d)) - math.Exp(c/d) + math.Exp(1)
		}, -32, 32, true
	}
	return nil, 0, 0, false
}

// Bounds returns the example domains; Branin uses its corrected rectangular domain.
func Bounds(name string, dim int) (lower, upper []float64, err error) {
	switch name {
	case "foxholes", "six_hump_camel", "branin", "goldstein_price":
		if dim != 2 {
			return nil, nil, fmt.Errorf("%s requires two dimensions", name)
		}
	}
	_, lo, hi, ok := Objective(name)
	if !ok || dim < 2 {
		return nil, nil, fmt.Errorf("invalid objective or dimensions")
	}
	if name == "branin" {
		return []float64{-5, 0}, []float64{10, 15}, nil
	}
	lower = make([]float64, dim)
	upper = make([]float64, dim)
	for j := range lower {
		lower[j] = lo
		upper[j] = hi
	}
	return
}
