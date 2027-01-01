library(rstan)
seen <- 23 + 1.5 * rnorm(12)
fit <- stan("radar.stan", data = list(n = 12, seen = seen))
print(fit, pars = c("speed", "noise"), probs = c(0.025, 0.975))
