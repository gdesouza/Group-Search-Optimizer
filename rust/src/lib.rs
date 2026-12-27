//! Gustavo de Souza's MATLAB Group Search Optimizer, ported to dependency-free Rust.
//! See PORTS.md for numerical behavior and benchmarking methodology.
use std::f64::consts::PI;

pub struct Random {
    pub state: u32,
}
impl Random {
    pub fn uniform(&mut self) -> f64 {
        self.state = self.state.wrapping_mul(1664525).wrapping_add(1013904223);
        (self.state as f64 + 0.5) / 4294967296.0
    }
    pub fn normal(&mut self) -> f64 {
        let u = self.uniform();
        let v = self.uniform();
        (-2.0 * u.ln()).sqrt() * (2.0 * PI * v).cos()
    }
}

#[derive(Clone, Debug)]
pub struct Options {
    pub popsize: usize,
    pub niterations: usize,
    pub nproducers: usize,
    pub nscroungers: f64,
    /// Zero selects round(sqrt(dim + 1)).
    pub a: f64,
    /// Zero selects pi / a^2.
    pub tmax: f64,
    /// Zero selects tmax / 2.
    pub amax: f64,
    /// Zero selects the bounding-box diagonal.
    pub lmax: f64,
    pub stall: usize,
    /// Zero disables early stopping.
    pub error: f64,
}
impl Default for Options {
    fn default() -> Self {
        Self {
            popsize: 48,
            niterations: 3000,
            nproducers: 1,
            nscroungers: 0.8,
            a: 0.0,
            tmax: 0.0,
            amax: 0.0,
            lmax: 0.0,
            stall: 10,
            error: 0.0,
        }
    }
}
#[derive(Debug)]
pub struct Result {
    pub population: Vec<Vec<f64>>,
    pub fitness: Vec<f64>,
    pub iterations: usize,
    pub evaluations: usize,
}

pub fn direction(phi: &[f64]) -> Vec<f64> {
    let mut d = Vec::with_capacity(phi.len() + 1);
    for (j, angle) in phi.iter().enumerate() {
        let mut v = angle.cos();
        for p in &phi[..j] {
            v *= p.sin();
        }
        d.push(v);
    }
    let mut v = 1.0;
    for p in phi {
        v *= p.sin();
    }
    d.push(v);
    d
}
fn ranked(fit: &[f64]) -> Vec<usize> {
    let mut order: Vec<usize> = (0..fit.len()).collect();
    order.sort_by(|&a, &b| fit[a].partial_cmp(&fit[b]).unwrap().then(a.cmp(&b)));
    order
}
fn evaluate<F: Fn(&[f64]) -> f64>(
    f: &F,
    x: &[f64],
    evaluations: &mut usize,
) -> std::result::Result<f64, String> {
    let value = f(x);
    *evaluations += 1;
    if !value.is_finite() {
        return Err("objective returned a non-finite value".into());
    }
    Ok(value)
}
fn bounded_move(
    point: &[f64],
    phi: &[f64],
    distance: f64,
    upper: &[f64],
    lower: &[f64],
) -> Vec<f64> {
    direction(phi)
        .iter()
        .enumerate()
        .map(|(j, d)| {
            let v = point[j] + distance * d;
            if v < lower[j] || v > upper[j] {
                point[j]
            } else {
                v
            }
        })
        .collect()
}

/// Minimize a finite deterministic scalar objective; return fitness-sorted members.
/// Coordinate rejection and producer focusing follow the MATLAB implementation.
pub fn optimize<F: Fn(&[f64]) -> f64>(
    objective: F,
    upper: &[f64],
    lower: &[f64],
    o: &Options,
    seed: u32,
) -> std::result::Result<Result, String> {
    let dim = upper.len();
    if dim < 2
        || lower.len() != dim
        || o.popsize < 2
        || o.nproducers < 1
        || o.nproducers > o.popsize
        || !o.nscroungers.is_finite()
        || !(0.0..=1.0).contains(&o.nscroungers)
        || o.stall < 2
        || !o.error.is_finite()
        || o.error < 0.0
        || [o.a, o.tmax, o.amax, o.lmax]
            .iter()
            .any(|v| !v.is_finite() || *v < 0.0)
        || upper
            .iter()
            .zip(lower)
            .any(|(u, l)| !u.is_finite() || !l.is_finite() || l >= u)
    {
        return Err("invalid bounds or optimizer options".into());
    }
    let a = if o.a == 0.0 {
        ((dim as f64 + 1.0).sqrt() + 0.5).floor()
    } else {
        o.a
    };
    let tmax = if o.tmax == 0.0 { PI / (a * a) } else { o.tmax };
    let amax = if o.amax == 0.0 { tmax / 2.0 } else { o.amax };
    let lmax = if o.lmax == 0.0 {
        upper
            .iter()
            .zip(lower)
            .map(|(u, l)| (u - l) * (u - l))
            .sum::<f64>()
            .sqrt()
    } else {
        o.lmax
    };
    let mut rng = Random { state: seed };
    let mut x: Vec<Vec<f64>> = (0..o.popsize)
        .map(|_| {
            (0..dim)
                .map(|j| lower[j] + rng.uniform() * (upper[j] - lower[j]))
                .collect()
        })
        .collect();
    let mut phi = vec![vec![PI / 4.0; dim - 1]; o.popsize];
    let mut phi0 = vec![vec![0.0; dim - 1]; o.popsize];
    let mut counters = vec![0; o.popsize];
    let mut evaluations = 0;
    let mut fit = Vec::with_capacity(o.popsize);
    for point in &x {
        fit.push(evaluate(&objective, point, &mut evaluations)?);
    }
    let mut previous = vec![false; o.popsize];
    let mut window = vec![9999.0; o.stall];
    let mut completed = 0;
    let ns = (o.nscroungers * (o.popsize - o.nproducers) as f64).ceil() as usize;
    for iteration in 0..o.niterations {
        let producers = ranked(&fit)[..o.nproducers].to_vec();
        let mut selected = vec![false; o.popsize];
        for &n in &producers {
            selected[n] = true;
        }
        let mut scroungers = Vec::with_capacity(ns);
        while scroungers.len() < ns {
            let n = (rng.uniform() * (o.popsize - 1) as f64 + 0.5).floor() as usize;
            if !selected[n] {
                selected[n] = true;
                scroungers.push(n);
            }
        }
        let rangers: Vec<usize> = (0..o.popsize).filter(|&i| !selected[i]).collect();
        for &n in &producers {
            if previous[n] {
                counters[n] += 1;
            }
            let r1 = rng.normal();
            let r2: Vec<f64> = (0..dim - 1).map(|_| rng.uniform()).collect();
            let angles = [
                phi[n].clone(),
                (0..dim - 1)
                    .map(|j| phi[n][j] + r2[j] * tmax / 2.0)
                    .collect(),
                (0..dim - 1)
                    .map(|j| phi[n][j] - r2[j] * tmax / 2.0)
                    .collect(),
            ];
            let candidates: Vec<Vec<f64>> = angles
                .iter()
                .map(|p| bounded_move(&x[n], p, r1 * lmax, upper, lower))
                .collect();
            let mut scores = Vec::with_capacity(3);
            for p in &candidates {
                scores.push(evaluate(&objective, p, &mut evaluations)?);
            }
            let mut best = None;
            let mut score = fit[n];
            for (i, &v) in scores.iter().enumerate() {
                if v < score {
                    best = Some(i);
                    score = v;
                }
            }
            if let Some(i) = best {
                x[n] = candidates[i].clone();
                phi[n] = angles[i].clone();
                fit[n] = score;
                counters[n] = 0;
                phi0[n] = phi[n].clone();
            } else if counters[n] > 5 {
                phi[n] = phi0[n].clone();
                counters[n] = 0;
            } else {
                for p in &mut phi[n] {
                    *p += rng.uniform() * amax;
                }
            }
        }
        for n in scroungers {
            let producer = producers[(rng.uniform() * producers.len() as f64).floor() as usize];
            let r2: Vec<f64> = (0..dim - 1).map(|_| rng.uniform()).collect();
            let r3: Vec<f64> = (0..dim).map(|_| rng.uniform()).collect();
            for j in 0..dim {
                x[n][j] += r3[j] * (x[producer][j] - x[n][j]);
            }
            for (j, p) in phi[n].iter_mut().enumerate() {
                *p += r2[j] * amax;
            }
            fit[n] = evaluate(&objective, &x[n], &mut evaluations)?;
        }
        for n in rangers {
            let r1 = rng.normal();
            for p in &mut phi[n] {
                *p += rng.uniform() * amax;
            }
            let d = direction(&phi[n]);
            for j in 0..dim {
                let v = x[n][j] + (a * r1) * d[j] * lmax;
                if v >= lower[j] && v <= upper[j] {
                    x[n][j] = v;
                }
            }
            fit[n] = evaluate(&objective, &x[n], &mut evaluations)?;
        }
        previous.fill(false);
        for &n in &producers {
            previous[n] = true;
        }
        window.rotate_left(1);
        window[o.stall - 1] = fit[producers[0]];
        completed = iteration + 1;
        if o.error > 0.0 {
            let mean = window.iter().sum::<f64>() / window.len() as f64;
            let variance = window.iter().map(|v| (v - mean) * (v - mean)).sum::<f64>()
                / (window.len() - 1) as f64;
            if variance.sqrt() < o.error {
                break;
            }
        }
    }
    let order = ranked(&fit);
    Ok(Result {
        population: order.iter().map(|&i| x[i].clone()).collect(),
        fitness: order.iter().map(|&i| fit[i]).collect(),
        iterations: completed,
        evaluations,
    })
}

pub type Objective = fn(&[f64]) -> f64;
pub fn objective(name: &str) -> Option<(Objective, f64, f64)> {
    match name {
        "schwefel222" => Some((
            |x| {
                let mut s = 0.0;
                let mut p = 1.0;
                for v in x {
                    s += v.abs();
                    p *= v.abs();
                }
                s + p
            },
            -10.0,
            10.0,
        )),
        "weighted_sphere" => Some((
            |x| {
                let mut s = 0.0;
                for i in 0..x.len() {
                    for v in &x[..=i] {
                        s += v * v;
                    }
                }
                s
            },
            -100.0,
            100.0,
        )),
        "max_abs" => Some((
            |x| x.iter().map(|v| v.abs()).fold(0.0, f64::max),
            -100.0,
            100.0,
        )),
        "shifted_sphere" => Some((
            |x| x.iter().map(|v| (v + 0.5) * (v + 0.5)).sum(),
            -100.0,
            100.0,
        )),
        "schwefel" => Some((
            |x| -x.iter().map(|v| v * v.abs().sqrt().sin()).sum::<f64>(),
            -500.0,
            500.0,
        )),
        "griewank" => Some((
            |x| {
                let mut s = 0.0;
                let mut p = 1.0;
                for (i, v) in x.iter().enumerate() {
                    s += v * v;
                    p *= (v / ((i + 1) as f64).sqrt()).cos();
                }
                s / 4000.0 - p + 1.0
            },
            -600.0,
            600.0,
        )),
        "foxholes" => Some((
            |x| {
                let grid = [-32.0, -16.0, 0.0, 16.0, 32.0];
                let mut s = 0.0;
                for j in 0..25 {
                    let a = x[0] - grid[j % 5];
                    let b = x[1] - grid[j / 5];
                    let a2 = a * a;
                    let b2 = b * b;
                    s += 1.0 / ((j + 1) as f64 + a2 * a2 * a2 + b2 * b2 * b2);
                }
                1.0 / (s + 0.002)
            },
            -65536.0,
            65536.0,
        )),
        "six_hump_camel" => Some((
            |x| {
                let a = x[0];
                let b = x[1];
                let a2 = a * a;
                let b2 = b * b;
                4.0 * a2 - 2.1 * a2 * a2 + (1.0 / 3.0) * a2 * a2 * a2 + a * b - 4.0 * b2
                    + 4.0 * b2 * b2
            },
            -5.0,
            5.0,
        )),
        "branin" => Some((
            |x| {
                let a = x[0];
                let b = x[1];
                let v = b - (5.1 / (4.0 * PI * PI)) * a * a + (5.0 / PI) * a - 6.0;
                v * v + 10.0 * (1.0 - 1.0 / (8.0 * PI)) * a.cos() + 10.0
            },
            0.0,
            15.0,
        )),
        "goldstein_price" => Some((
            |x| {
                let a = x[0];
                let b = x[1];
                let c1 = a + b + 1.0;
                let c3 = 2.0 * a - 3.0 * b;
                let c2 = 19.0 - 14.0 * a + 3.0 * a * a - 14.0 * b + 6.0 * a * b + 3.0 * b * b;
                let c4 = 18.0 - 32.0 * a + 12.0 * a * a + 48.0 * b - 36.0 * a * b + 27.0 * b * b;
                (1.0 + c1 * c1 * c2) * (30.0 + c3 * c3 * c4)
            },
            -2.0,
            2.0,
        )),
        "sphere" => Some((|x| x.iter().map(|v| v * v).sum(), -100.0, 100.0)),
        "rosenbrock" => Some((
            |x| {
                x.windows(2)
                    .map(|w| {
                        let a = w[0] * w[0] - w[1];
                        let b = w[0] - 1.0;
                        100.0 * a * a + b * b
                    })
                    .sum()
            },
            -30.0,
            30.0,
        )),
        "rastrigin" => Some((
            |x| {
                x.iter()
                    .map(|v| v * v - 10.0 * (2.0 * PI * v).cos() + 10.0)
                    .sum()
            },
            -5.12,
            5.12,
        )),
        "ackley" => Some((
            |x| {
                let d = x.len() as f64;
                20.0 - 20.0 * (-0.2 * (x.iter().map(|v| v * v).sum::<f64>() / d).sqrt()).exp()
                    - (x.iter().map(|v| (2.0 * PI * v).cos()).sum::<f64>() / d).exp()
                    + 1.0_f64.exp()
            },
            -32.0,
            32.0,
        )),
        _ => None,
    }
}

/// Example domains, including a corrected rectangular Branin domain.
pub fn bounds(name: &str, dim: usize) -> std::result::Result<(Vec<f64>, Vec<f64>), String> {
    if matches!(
        name,
        "foxholes" | "six_hump_camel" | "branin" | "goldstein_price"
    ) && dim != 2
    {
        return Err(format!("{name} requires two dimensions"));
    }
    let (_, lo, hi) = objective(name).ok_or("unknown objective")?;
    if dim < 2 {
        return Err("dimensions must be >= 2".into());
    }
    if name == "branin" {
        return Ok((vec![-5.0, 0.0], vec![10.0, 15.0]));
    }
    Ok((vec![lo; dim], vec![hi; dim]))
}
