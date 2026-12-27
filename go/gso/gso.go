// Package gso ports Gustavo de Souza's MATLAB Group Search Optimizer.
package gso

import (
	"fmt"
	"math"
	"sort"
)

type Random struct{ State uint32 }

func (r *Random) Uniform() float64 {
	r.State = 1664525*r.State + 1013904223
	return (float64(r.State) + 0.5) / 4294967296.0
}
func (r *Random) Normal() float64 {
	u := r.Uniform()
	v := r.Uniform()
	return math.Sqrt(-2*math.Log(u)) * math.Cos(2*math.Pi*v)
}

type Options struct {
	Popsize, Niterations, Nproducers int
	Nscroungers, A, Tmax, Amax, Lmax float64
	Stall                            int
	Error                            float64
}

func DefaultOptions() Options {
	return Options{Popsize: 48, Niterations: 3000, Nproducers: 1, Nscroungers: 0.8, Stall: 10}
}

type Result struct {
	Population              [][]float64
	Fitness                 []float64
	Iterations, Evaluations int
}

func finite(v float64) bool       { return !math.IsNaN(v) && !math.IsInf(v, 0) }
func clone(x []float64) []float64 { return append([]float64(nil), x...) }
func Direction(phi []float64) []float64 {
	d := make([]float64, len(phi)+1)
	for j, p := range phi {
		d[j] = math.Cos(p)
		for q := 0; q < j; q++ {
			d[j] *= math.Sin(phi[q])
		}
	}
	d[len(phi)] = 1
	for _, p := range phi {
		d[len(phi)] *= math.Sin(p)
	}
	return d
}
func ranked(fit []float64) []int {
	order := make([]int, len(fit))
	for i := range order {
		order[i] = i
	}
	sort.Slice(order, func(i, j int) bool {
		a, b := order[i], order[j]
		if fit[a] == fit[b] {
			return a < b
		}
		return fit[a] < fit[b]
	})
	return order
}

// Optimize minimizes a finite deterministic objective, returning fitness-sorted members.
// Bounds and coordinate rejection follow the MATLAB implementation; see PORTS.md.
func Optimize(objective func([]float64) float64, upper, lower []float64, o Options, seed uint32) (Result, error) {
	dim := len(upper)
	invalid := func() (Result, error) { return Result{}, fmt.Errorf("invalid bounds or optimizer options") }
	if dim < 2 || len(lower) != dim || o.Popsize < 2 || o.Niterations < 0 || o.Nproducers < 1 || o.Nproducers > o.Popsize || !finite(o.Nscroungers) || o.Nscroungers < 0 || o.Nscroungers > 1 || o.Stall < 2 || !finite(o.Error) || o.Error < 0 {
		return invalid()
	}
	for j, u := range upper {
		if !finite(u) || !finite(lower[j]) || lower[j] >= u {
			return invalid()
		}
	}
	for _, v := range []float64{o.A, o.Tmax, o.Amax, o.Lmax} {
		if !finite(v) || v < 0 {
			return invalid()
		}
	}
	a := o.A
	if a == 0 {
		a = math.Floor(math.Sqrt(float64(dim+1)) + 0.5)
	}
	tmax := o.Tmax
	if tmax == 0 {
		tmax = math.Pi / (a * a)
	}
	amax := o.Amax
	if amax == 0 {
		amax = tmax / 2
	}
	lmax := o.Lmax
	if lmax == 0 {
		for j, u := range upper {
			v := u - lower[j]
			lmax += v * v
		}
		lmax = math.Sqrt(lmax)
	}
	rng := Random{seed}
	result := Result{}
	var objectiveErr error
	evaluate := func(p []float64) float64 {
		v := objective(p)
		result.Evaluations++
		if !finite(v) {
			objectiveErr = fmt.Errorf("objective returned a non-finite value")
		}
		return v
	}
	move := func(point, angles []float64, distance float64) []float64 {
		d := Direction(angles)
		out := make([]float64, dim)
		for j := range out {
			v := point[j] + distance*d[j]
			if v < lower[j] || v > upper[j] {
				v = point[j]
			}
			out[j] = v
		}
		return out
	}
	x := make([][]float64, o.Popsize)
	phi := make([][]float64, o.Popsize)
	phi0 := make([][]float64, o.Popsize)
	counters := make([]int, o.Popsize)
	fit := make([]float64, o.Popsize)
	for i := range x {
		x[i] = make([]float64, dim)
		phi[i] = make([]float64, dim-1)
		phi0[i] = make([]float64, dim-1)
		for j := range x[i] {
			x[i][j] = lower[j] + rng.Uniform()*(upper[j]-lower[j])
		}
		for j := range phi[i] {
			phi[i][j] = math.Pi / 4
		}
		fit[i] = evaluate(x[i])
	}
	if objectiveErr != nil {
		return Result{}, objectiveErr
	}
	previous := make([]bool, o.Popsize)
	window := make([]float64, o.Stall)
	for i := range window {
		window[i] = 9999
	}
	ns := int(math.Ceil(o.Nscroungers * float64(o.Popsize-o.Nproducers)))
	for iteration := 0; iteration < o.Niterations; iteration++ {
		producers := ranked(fit)[:o.Nproducers]
		selected := make([]bool, o.Popsize)
		for _, n := range producers {
			selected[n] = true
		}
		scroungers := make([]int, 0, ns)
		for len(scroungers) < ns {
			n := int(math.Floor(rng.Uniform()*float64(o.Popsize-1) + 0.5))
			if !selected[n] {
				selected[n] = true
				scroungers = append(scroungers, n)
			}
		}
		rangers := []int{}
		for i, s := range selected {
			if !s {
				rangers = append(rangers, i)
			}
		}
		for _, n := range producers {
			if previous[n] {
				counters[n]++
			}
			r1 := rng.Normal()
			r2 := make([]float64, dim-1)
			for j := range r2 {
				r2[j] = rng.Uniform()
			}
			angles := [][]float64{clone(phi[n]), make([]float64, dim-1), make([]float64, dim-1)}
			for j := range r2 {
				angles[1][j] = phi[n][j] + r2[j]*tmax/2
				angles[2][j] = phi[n][j] - r2[j]*tmax/2
			}
			candidates := make([][]float64, 3)
			scores := make([]float64, 3)
			for i := range candidates {
				candidates[i] = move(x[n], angles[i], r1*lmax)
				scores[i] = evaluate(candidates[i])
			}
			best := -1
			score := fit[n]
			for i, v := range scores {
				if v < score {
					best = i
					score = v
				}
			}
			if best >= 0 {
				x[n] = candidates[best]
				phi[n] = angles[best]
				fit[n] = score
				counters[n] = 0
				phi0[n] = clone(phi[n])
			} else if counters[n] > 5 {
				phi[n] = clone(phi0[n])
				counters[n] = 0
			} else {
				for j := range phi[n] {
					phi[n][j] += rng.Uniform() * amax
				}
			}
		}
		for _, n := range scroungers {
			p := producers[int(math.Floor(rng.Uniform()*float64(len(producers))))]
			r2 := make([]float64, dim-1)
			r3 := make([]float64, dim)
			for j := range r2 {
				r2[j] = rng.Uniform()
			}
			for j := range r3 {
				r3[j] = rng.Uniform()
			}
			for j := range x[n] {
				x[n][j] += r3[j] * (x[p][j] - x[n][j])
			}
			for j := range phi[n] {
				phi[n][j] += r2[j] * amax
			}
			fit[n] = evaluate(x[n])
		}
		for _, n := range rangers {
			r1 := rng.Normal()
			for j := range phi[n] {
				phi[n][j] += rng.Uniform() * amax
			}
			d := Direction(phi[n])
			for j := range x[n] {
				v := x[n][j] + (a*r1)*d[j]*lmax
				if v >= lower[j] && v <= upper[j] {
					x[n][j] = v
				}
			}
			fit[n] = evaluate(x[n])
		}
		if objectiveErr != nil {
			return Result{}, objectiveErr
		}
		for i := range previous {
			previous[i] = false
		}
		for _, n := range producers {
			previous[n] = true
		}
		copy(window, window[1:])
		window[len(window)-1] = fit[producers[0]]
		result.Iterations = iteration + 1
		if o.Error > 0 {
			mean := 0.0
			for _, v := range window {
				mean += v
			}
			mean /= float64(len(window))
			variance := 0.0
			for _, v := range window {
				d := v - mean
				variance += d * d
			}
			if math.Sqrt(variance/float64(len(window)-1)) < o.Error {
				break
			}
		}
	}
	order := ranked(fit)
	for _, i := range order {
		result.Population = append(result.Population, x[i])
		result.Fitness = append(result.Fitness, fit[i])
	}
	return result, nil
}
