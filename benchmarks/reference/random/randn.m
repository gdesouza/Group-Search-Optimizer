function value = randn(n)
  assert(n == 1);
  u = rand();
  v = rand();
  value = sqrt(-2 * log(u)) * cos(2*pi*v);
end
