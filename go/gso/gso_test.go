package gso

import (
	"math"
	"reflect"
	"testing"
)

func TestRandom(t *testing.T) {
	r := Random{42}
	for _, v := range []uint32{1083814273, 378494188, 2479403867, 955863294} {
		r.Uniform()
		if r.State != v {
			t.Fatal(r.State, v)
		}
	}
}
func TestDirection(t *testing.T) {
	s := 0.0
	for _, v := range Direction([]float64{0.3, 1.2, -0.8}) {
		s += v * v
	}
	if math.Abs(s-1) > 1e-14 {
		t.Fatal(s)
	}
}
func TestOptimize(t *testing.T) {
	f, _, _, _ := Objective("sphere")
	for _, producers := range []int{1, 2, 12} {
		o := DefaultOptions()
		o.Popsize = 12
		o.Niterations = 20
		o.Nproducers = producers
		r, e := Optimize(f, []float64{10, 10, 10}, []float64{-10, -10, -10}, o, 42)
		if e != nil {
			t.Fatal(e)
		}
		if r.Evaluations != 12+20*(12+2*producers) || r.Iterations != 20 {
			t.Fatal(r)
		}
		for i, x := range r.Population {
			for _, v := range x {
				if v < -10 || v > 10 {
					t.Fatal(x)
				}
			}
			if f(x) != r.Fitness[i] {
				t.Fatal(x)
			}
			if i > 0 && r.Fitness[i] < r.Fitness[i-1] {
				t.Fatal(r.Fitness)
			}
		}
		again, e := Optimize(f, []float64{10, 10, 10}, []float64{-10, -10, -10}, o, 42)
		if e != nil || !reflect.DeepEqual(r, again) {
			t.Fatal("not reproducible", e)
		}
	}
	o := DefaultOptions()
	o.Niterations = 300
	r, e := Optimize(f, []float64{10, 10, 10}, []float64{-10, -10, -10}, o, 42)
	if e != nil || r.Fitness[0] > 1e-6 {
		t.Fatal(r, e)
	}
}
func TestStop(t *testing.T) {
	f, _, _, _ := Objective("sphere")
	o := DefaultOptions()
	o.Niterations = 0
	r, e := Optimize(f, []float64{10, 10}, []float64{-10, -10}, o, 42)
	if e != nil || r.Iterations != 0 || r.Evaluations != 48 {
		t.Fatal(r, e)
	}
	o.Popsize = 12
	o.Niterations = 100
	o.Stall = 4
	o.Error = 0.01
	r, e = Optimize(func(_ []float64) float64 { return 3 }, []float64{10, 10}, []float64{-10, -10}, o, 42)
	if e != nil || r.Iterations != 4 || r.Evaluations != 68 {
		t.Fatal(r, e)
	}
}
func TestInvalid(t *testing.T) {
	f, _, _, _ := Objective("sphere")
	o := DefaultOptions()
	for _, bounds := range [][][]float64{{{1}, {0}}, {{1, 1}, {0}}, {{1, 1}, {2, 0}}, {{math.Inf(1), 1}, {0, 0}}} {
		if _, e := Optimize(f, bounds[0], bounds[1], o, 42); e == nil {
			t.Fatal(bounds)
		}
	}
	for _, mutate := range []func(*Options){func(o *Options) { o.Nproducers = 0 }, func(o *Options) { o.Nscroungers = 1.2 }, func(o *Options) { o.Stall = 1 }, func(o *Options) { o.Niterations = -1 }, func(o *Options) { o.Lmax = math.NaN() }} {
		bad := o
		mutate(&bad)
		if _, e := Optimize(f, []float64{1, 1}, []float64{0, 0}, bad, 42); e == nil {
			t.Fatal(bad)
		}
	}
	if _, e := Optimize(func(_ []float64) float64 { return math.NaN() }, []float64{1, 1}, []float64{0, 0}, o, 42); e == nil {
		t.Fatal("non-finite objective accepted")
	}
}
func TestObjectiveMinima(t *testing.T) {
	for _, name := range []string{"sphere", "rosenbrock", "rastrigin", "ackley"} {
		f, _, _, ok := Objective(name)
		x := []float64{0, 0, 0}
		if name == "rosenbrock" {
			x = []float64{1, 1, 1}
		}
		if !ok || math.Abs(f(x)) > 1e-12 {
			t.Fatal(name)
		}
	}
}
