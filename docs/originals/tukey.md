# Tukey 1977: *Exploratory Data Analysis*

Addison-Wesley, 688 pages. Not free online.

How this was read: **secondary**. From summaries, reviews and the well-known methods the book gave (stem-and-leaf, box plot, median polish, resistant line, 3RSSH). Chapter numbers are approximate.

## The gist

| # | Plain words | Where |
|---|---|---|
| 1 | **Look before you test.** Exploring and confirming are two jobs. | Preface, ch. 1 |
| 2 | Use **resistant** summaries: median, hinges, the **five numbers**. One wild value should not move them. | ch. 2 "Schematic summaries" (box plot) |
| 3 | **Re-express**: take roots, logs or reciprocals until the data are straight and the spread is even. The "ladder of powers". | ch. 3 "Easy re-expression"; ch. 6 "Straightening curves" |
| 4 | **Data = fit + residual.** Always look at the residuals; they are the next thing to explain. | throughout; ch. 5 plots of relationship |
| 5 | Quick hand methods: stem-and-leaf, median polish for two-way tables, running medians to smooth. | ch. 1, ch. 7 smoothing, ch. 10–11 two-way tables |

## 3 ideas rarely used today

| Idea | Why it is forgotten | Why it matters |
|---|---|---|
| **Median polish**: fit rows + columns of a table by medians, not means. | ANOVA in SPSS does means. | One bad cell does not spoil the table. Fast, readable, good for SPSS users. |
| **Resistant line** (three groups, medians of each) and **3RSSH smoothing** (running medians, then Hanning). | Least squares and splines won. | Sensor data with spikes: the car, Kalman inputs. |
| **Hanging rootogram**: bars hang from the fitted curve on a square-root scale. | Few plot libraries have it. | You see misfit by eye, with equal noise everywhere (the root steadies counts). |

## What Plexi could offer

| Kind | Proposal |
|---|---|
| Package | `data.look(table)`: **EDA defaults**. For each column: five numbers, a box plot, a stem-and-leaf, outliers named, and a suggested re-expression ("log makes this straight"). One word, everything shown; suits a reader who prefers pictures. |
| Check | **Resistance check**: when a mean or least-squares fit moves a lot if one row is removed, say so and offer the median / resistant line. |
| Word | `fit ... gives fit, residual`: every fit in packages/fit returns the residuals too, and `chart` shows them by default. |
| Package | `stats.median_polish(table)`, `fit.resistant_line(x, y)`, `waves.smooth_3rssh(x)`, `chart.rootogram(counts, model)`. |
| Teach | Re-expression as a slider over the ladder of powers, the plot changing live. |
