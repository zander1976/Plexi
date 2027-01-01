data { int n; vector[n] seen; }
parameters { real speed; real<lower=0> noise; }
model {
  speed ~ normal(20, 2);
  noise ~ lognormal(0, 1);
  seen ~ normal(speed, noise);
}
