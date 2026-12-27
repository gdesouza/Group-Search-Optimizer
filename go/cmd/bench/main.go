package main

import (
	"encoding/json"
	"fmt"
	"github.com/gdesouza/Group-Search-Optimizer/go/gso"
	"os"
	"strconv"
	"time"
)

func run() error {
	if len(os.Args) != 9 {
		return fmt.Errorf("expected: objective dimensions iterations population seed runs warmups producers")
	}
	name := os.Args[1]
	v := make([]int, 7)
	for i, s := range os.Args[2:] {
		n, e := strconv.ParseInt(s, 10, 64)
		if e != nil {
			return e
		}
		v[i] = int(n)
	}
	dim, it, pop, seed, runs, warmups, producers := v[0], v[1], v[2], v[3], v[4], v[5], v[6]
	if dim < 2 || it < 0 || pop < 2 || seed < 0 || uint64(seed) > 0xffffffff || runs < 1 || warmups < 0 {
		return fmt.Errorf("invalid benchmark arguments")
	}
	objective, _, _, ok := gso.Objective(name)
	if !ok {
		return fmt.Errorf("unknown objective %q", name)
	}
	o := gso.DefaultOptions()
	o.Popsize = pop
	o.Niterations = it
	o.Nproducers = producers
	lower, upper, err := gso.Bounds(name, dim)
	if err != nil {
		return err
	}
	encoder := json.NewEncoder(os.Stdout)
	for i := -warmups; i < runs; i++ {
		offset := i
		if offset < 0 {
			offset = 0
		}
		runSeed := uint32(seed) + uint32(offset)
		start := time.Now()
		r, e := gso.Optimize(objective, upper, lower, o, runSeed)
		elapsed := time.Since(start).Seconds()
		if e != nil {
			return e
		}
		if i >= 0 {
			if e := encoder.Encode(map[string]any{"language": "go", "objective": name, "dimensions": dim, "population": pop, "seed": runSeed, "run": i, "seconds": elapsed, "iterations": r.Iterations, "evaluations": r.Evaluations, "best_fitness": r.Fitness[0], "best_position": r.Population[0]}); e != nil {
				return e
			}
		}
	}
	return nil
}
func main() {
	if e := run(); e != nil {
		fmt.Fprintln(os.Stderr, e)
		os.Exit(1)
	}
}
