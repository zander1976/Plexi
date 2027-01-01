T = 0.1; n = 200; q = 0.5^2; r = 2^2;
v = 10 + cumsum(0.5 * T * randn(n, 1)); truth = cumsum(v * T); told = truth + 2 * randn(n, 1);
F = [1 T; 0 1]; H = [1 0]; Q = q * [T^4/4 T^3/2; T^3/2 T^2];
x = [0; 0]; P = 100 * eye(2); guess = zeros(n, 1);
for t = 1:n
    x = F * x; P = F * P * F' + Q;
    K = P * H' / (H * P * H' + r);
    x = x + K * (told(t) - H * x); P = (eye(2) - K * H) * P;
    guess(t) = x(1);
end
fprintf('GPS %.3f, filter %.3f\n', rms(told(51:end) - truth(51:end)), rms(guess(51:end) - truth(51:end)))
fprintf('speed %.3f +- %.3f\n', x(2), sqrt(P(2, 2)))
