function value = reference_objective(x)
  global reference_name reference_evaluations;
  reference_evaluations = reference_evaluations + 1;
  switch reference_name
    case 'sphere'
      value = sum(x.^2);
    case 'rosenbrock'
      value = sum(100*(x(1:end-1).^2-x(2:end)).^2+(x(1:end-1)-1).^2);
    case 'rastrigin'
      value = sum(x.^2-10*cos(2*pi*x)+10);
    case 'ackley'
      value = 20-20*exp(-0.2*sqrt(sum(x.^2)/numel(x)))-exp(sum(cos(2*pi*x))/numel(x))+exp(1);
    case 'schwefel222', value=f2(x);
    case 'weighted_sphere', value=f3(x);
    case 'max_abs', value=f4(x);
    case 'shifted_sphere', value=f6(x);
    case 'schwefel', value=f8(x);
    case 'griewank', value=f11(x);
    case 'foxholes', value=fun14(x);
    case 'six_hump_camel', value=fun16(x);
    case 'branin', value=fun17(x);
    case 'goldstein_price', value=fun18(x);
  end
end
