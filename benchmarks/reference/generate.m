% Run with GNU Octave. The original matlab/libgso files are not modified.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
addpath(fullfile(root, 'matlab', 'libgso'));
addpath(here);
addpath(fullfile(root,'examples'));
addpath(fullfile(here, 'random'));
global portable_state reference_name reference_evaluations;
specs = {'sphere',3,0,12,42,1; 'sphere',3,1,12,42,1;
         'sphere',3,8,12,42,1; 'sphere',3,8,12,42,2;
         'sphere',5,20,12,7,1; 'sphere',2,8,12,0,12;
         'rosenbrock',3,8,12,42,1; 'rastrigin',2,8,12,42,1;
         'ackley',3,8,12,42,1};
specs = [specs; {'schwefel222',3,8,12,42,1; 'weighted_sphere',3,8,12,42,1;
         'max_abs',3,8,12,42,1; 'shifted_sphere',3,8,12,42,1;
         'schwefel',3,8,12,42,1; 'griewank',3,8,12,42,1;
         'foxholes',2,8,12,42,1; 'six_hump_camel',2,8,12,42,1;
         'branin',2,8,12,42,1; 'goldstein_price',2,8,12,42,1}];
fixtures = {};
for i=1:rows(specs)
  reference_name = specs{i,1}; dim=specs{i,2}; niter=specs{i,3};
  pop=specs{i,4}; seed=specs{i,5}; producers=specs{i,6};
  switch reference_name
    case 'sphere', limit=100;
    case 'rosenbrock', limit=30;
    case 'rastrigin', limit=5.12;
    case 'ackley', limit=32;
    case 'schwefel222', limit=10;
    case {'weighted_sphere','max_abs','shifted_sphere'}, limit=100;
    case 'schwefel', limit=500;
    case 'griewank', limit=600;
    case 'foxholes', limit=65536;
    case 'six_hump_camel', limit=5;
    case 'branin', limit=15;
    case 'goldstein_price', limit=2;
  end
  upper=limit*ones(1,dim); lower=-upper;
  % The original Branin example has reversed bounds; use its standard domain.
  if strcmp(reference_name,'branin'), lower=[-5 0]; upper=[10 15]; end
  options=gsoptions();
  options.popsize=pop; options.niterations=niter;
  options.nproducers=producers; options.nscroungers=0.8;
  options.a=round(sqrt(dim+1)); options.tmax=pi/options.a^2;
  options.amax=options.tmax/2; options.lmax=sqrt(sum((upper-lower).^2));
  options.stall=10; options.error=0; options.verbose=0;
  portable_state=seed; reference_evaluations=0;
  [x,fit]=gso(@reference_objective,upper,lower,options);
  [fit,order]=sort(fit); x=x(order,:);
  fixtures{end+1}=struct('objective',reference_name,'dimensions',dim,'iterations',niter,
     'population',pop,'seed',seed,'producers',producers,'evaluations',reference_evaluations,
     'best_fitness',fit(1),'best_position',x(1,:));
end
fid=fopen(fullfile(here,'fixtures.json'),'w');
assert(fid >= 0);
fprintf(fid,'%s\n',jsonencode(fixtures));
fclose(fid);
fprintf('Generated %d fixtures from unmodified matlab/libgso.\n',numel(fixtures));
