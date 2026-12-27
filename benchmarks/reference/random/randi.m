function value = randi(imax, n)
  assert(n == 1);
  value = floor(rand() * imax) + 1;
end
