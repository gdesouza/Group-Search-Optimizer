function values = rand(varargin)
  % Feed the original algorithm the ports' portable stream, in row-major order.
  global portable_state;
  if nargin == 0
    shape = [1 1];
  elseif nargin == 1
    shape = [varargin{1} varargin{1}];
  elseif nargin == 2
    shape = [varargin{1} varargin{2}];
  else
    error('reference rand supports only scalar and matrix draws');
  end
  values = zeros(shape);
  for row = 1:shape(1)
    for col = 1:shape(2)
      portable_state = mod(1664525 * portable_state + 1013904223, 4294967296);
      values(row,col) = (portable_state + 0.5) / 4294967296;
    end
  end
end
