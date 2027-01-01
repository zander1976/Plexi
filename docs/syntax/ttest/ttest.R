d <- read.csv("trial.csv")
t.test(bp ~ group, data = d)
summary(lm(bp ~ dose + age, data = d))
aggregate(bp ~ group, data = d, FUN = mean)
