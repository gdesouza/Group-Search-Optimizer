use gso::{bounds, objective, optimize, Options};
use std::{env, time::Instant};

fn run() -> Result<(), String> {
    let args: Vec<String> = env::args().collect();
    if args.len() != 9 {
        return Err(
            "expected: objective dimensions iterations population seed runs warmups producers"
                .into(),
        );
    }
    let name = &args[1];
    let values: Vec<usize> = args[2..]
        .iter()
        .map(|s| s.parse::<usize>())
        .collect::<Result<_, _>>()
        .map_err(|e| e.to_string())?;
    let (dim, it, pop, seed, runs, warmups, producers) = (
        values[0], values[1], values[2], values[3], values[4], values[5], values[6],
    );
    if dim < 2 || pop < 2 || seed > u32::MAX as usize || runs < 1 {
        return Err("invalid benchmark arguments".into());
    }
    let (f, _, _) = objective(name).ok_or("unknown objective")?;
    let o = Options {
        popsize: pop,
        niterations: it,
        nproducers: producers,
        ..Options::default()
    };
    let (lower, upper) = bounds(name, dim)?;
    for i in 0..warmups + runs {
        let run = i.saturating_sub(warmups);
        let run_seed = (seed as u32).wrapping_add(run as u32);
        let start = Instant::now();
        let r = optimize(f, &upper, &lower, &o, run_seed)?;
        let elapsed = start.elapsed().as_secs_f64();
        if i >= warmups {
            // All strings are validated objective names; all floats are finite.
            println!("{{\"language\":\"rust\",\"objective\":\"{}\",\"dimensions\":{},\"population\":{},\"seed\":{},\"run\":{},\"seconds\":{},\"iterations\":{},\"evaluations\":{},\"best_fitness\":{},\"best_position\":{:?}}}",
                name,dim,pop,run_seed,run,elapsed,r.iterations,r.evaluations,r.fitness[0],r.population[0]);
        }
    }
    Ok(())
}
fn main() {
    if let Err(e) = run() {
        eprintln!("{e}");
        std::process::exit(1);
    }
}
