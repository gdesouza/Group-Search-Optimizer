use gso::{direction, objective, optimize, Options, Random};

#[test]
fn random_stream() {
    let mut r = Random { state: 42 };
    for v in [1083814273, 378494188, 2479403867, 955863294] {
        r.uniform();
        assert_eq!(r.state, v);
    }
}
#[test]
fn unit_direction() {
    let norm: f64 = direction(&[0.3, 1.2, -0.8]).iter().map(|v| v * v).sum();
    assert!((norm - 1.0).abs() < 1e-14);
}
#[test]
fn results_and_work() {
    let (f, _, _) = objective("sphere").unwrap();
    for producers in [1, 2, 12] {
        let o = Options {
            popsize: 12,
            niterations: 20,
            nproducers: producers,
            ..Options::default()
        };
        let r = optimize(f, &[10.0; 3], &[-10.0; 3], &o, 42).unwrap();
        assert_eq!(r.evaluations, 12 + 20 * (12 + 2 * producers));
        assert_eq!(r.iterations, 20);
        assert_eq!(r.population.len(), 12);
        for (x, score) in r.population.iter().zip(&r.fitness) {
            assert!(x.iter().all(|v| (-10.0..=10.0).contains(v)));
            assert_eq!(f(x), *score);
        }
        assert!(r.fitness.windows(2).all(|w| w[0] <= w[1]));
        let again = optimize(f, &[10.0; 3], &[-10.0; 3], &o, 42).unwrap();
        assert_eq!(r.population, again.population);
        assert_eq!(r.fitness, again.fitness);
    }
    let o = Options {
        niterations: 300,
        ..Options::default()
    };
    assert!(
        optimize(f, &[10.0; 3], &[-10.0; 3], &o, 42)
            .unwrap()
            .fitness[0]
            < 1e-6
    );
}
#[test]
fn stopping() {
    let o = Options {
        niterations: 0,
        ..Options::default()
    };
    let r = optimize(|x| x.iter().sum(), &[10.0; 2], &[-10.0; 2], &o, 42).unwrap();
    assert_eq!((r.iterations, r.evaluations), (0, 48));
    let o = Options {
        popsize: 12,
        niterations: 100,
        stall: 4,
        error: 0.01,
        ..Options::default()
    };
    let r = optimize(|_| 3.0, &[10.0; 2], &[-10.0; 2], &o, 42).unwrap();
    assert_eq!((r.iterations, r.evaluations), (4, 68));
}
#[test]
fn invalid_inputs() {
    let (f, _, _) = objective("sphere").unwrap();
    let o = Options::default();
    for (u, l) in [
        (vec![1.0], vec![0.0]),
        (vec![1.0, 1.0], vec![0.0]),
        (vec![1.0, 1.0], vec![2.0, 0.0]),
        (vec![f64::INFINITY, 1.0], vec![0.0, 0.0]),
    ] {
        assert!(optimize(f, &u, &l, &o, 42).is_err());
    }
    for bad in [
        Options {
            nproducers: 0,
            ..o.clone()
        },
        Options {
            nscroungers: 1.2,
            ..o.clone()
        },
        Options {
            stall: 1,
            ..o.clone()
        },
        Options {
            lmax: f64::NAN,
            ..o.clone()
        },
    ] {
        assert!(optimize(f, &[1.0; 2], &[0.0; 2], &bad, 42).is_err());
    }
    assert!(optimize(|_| f64::NAN, &[1.0; 2], &[0.0; 2], &o, 42).is_err());
}
#[test]
fn objective_minima() {
    for name in ["sphere", "rosenbrock", "rastrigin", "ackley"] {
        let (f, _, _) = objective(name).unwrap();
        let x = if name == "rosenbrock" {
            [1.0; 3]
        } else {
            [0.0; 3]
        };
        assert!(f(&x).abs() < 1e-12);
    }
}
