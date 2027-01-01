# Data: load, clean, transform

For people who do this in SPSS, R or pandas at work: read a file with its kinds, labels and missing codes, select, compute, recode,
summarise by group, merge, sort and crosstab. Each step is below in four forms: SPSS, R, Plexi as it runs today, and what Plexi could say
next (marked *proposed*, not built). `examples/survey2` does the whole job on 240 made-up patients, and `python/tests/test_survey2.py`
checks every number against Python.

The rules stay the same as everywhere in Plexi:

- **Memory up front.** A table is `trial = room for 10000 patient, packed by field`: a column for each field, as pandas and Polars keep it.
  Nothing grows behind your back.
- **The layout is the schema.** `layout patient { int group, float bp }` says which columns are read and what kind each is. A name
  written wrong stops: `this table has no column called bpx`.
- **Rows at once.** A compute is for every row (`each`, or a whole column at once), on all cores, with the same bits on one core or all.
- **The field's words.** `where`, `by`, `missing`, `label`, `describe`, `cross`: what a statistician says.

## 1. Load a CSV with kinds, labels and missing codes

```
SPSS    GET DATA /TYPE=TXT /FILE='trial.csv' /DELIMITERS="," /FIRSTCASE=2 /VARIABLES=id F4 group A8 age F3 bp F5.1.
        MISSING VALUES age (99) satisfied (9).
R       trial <- read.csv("trial.csv", na.strings = c("", "NA", "99"))
Plexi   layout patient { int id, int group, float age, float bp, float satisfied }
        memory { trial = room for 10000 patient, packed by field }
        table.missing("age", "99")                  // as MISSING VALUES: this code is missing in this column
        table.missing("satisfied", "9")
        table.read("trial.csv", patient, into trial)
```

- A column with words (`drug`, `placebo`) goes in an `int` field. The same word is the same number in every file read.
- **Missing is never a number by accident.** An empty cell, `NA`, `N/A`, `NaN`, `nan`, `.` and your own codes are missing: `nan` in a
  float or double field, `table.missing_whole` in an int field. Before, an empty cell was 0, which a mean takes in without a word.
  `nan` cannot go unseen: a mean with one in it is `nan`, and it prints as `?`.
- A field that the program works out itself (`bmi`) is not in the file: `table.worked_out("bmi")` says so, and read leaves it missing.
  Without that, a name not in the file still stops, so a typo is never a silent empty column.
- `table.write` writes a missing cell as an empty cell, and words as words again.

*Proposed:* the schema in the layout, where SPSS keeps it in the dictionary:

```
layout patient {
    int   id
    word  group                     // read as words, compared by word, written as words
    float age      missing 99       // MISSING VALUES in the layout, so every file read with it knows
    float bmi      not in file
}
```

## 2. Select rows (`where`)

```
SPSS    SELECT IF group = 'drug'.          or  TEMPORARY. SELECT IF ...
R       subset(trial, group == "drug")     or  trial[trial$group == "drug", ]
pandas  trial[trial.group == "drug"]
Plexi   stats.mean(trial.bp where group == "drug")
        count(trial where group == "drug" and age > 60)
        in order trial as p where band == "adult" or band == "senior" { add p to adults }
```

**Built: a word column is compared by its word.** `group == "drug"` asks `table.code("drug")` for the number of that word, so it does not
matter which word came first in the file. Before, the statistician had to write `group == 0`, and 0 was "drug" only because drug was on the
first row. Sorted another way, the labels swapped without a word (the review of 1 January). A word that no table had stops
(`no table that was read has this word`), so `"Drug"` for `"drug"` does not quietly find 0 rows. Both compilers do it, with the same words:
an `int` beside `==` or `!=` and a text is `table.code(text)`, and without `use table` it says where the numbers of words are.

Why syntax and not only `table.code("drug")`: the field's way of writing it is `group == "drug"`, in SPSS, R and pandas alike, and the
safe form has to be the easiest one.

*Careful with missing:* `band != "child"` is true for a row whose band is missing, as `NA != "child"` would be in Python. SPSS drops such a
row (missing is neither true nor false). Say what you mean: `band == "adult" or band == "senior"`, or `not table.is_missing(band) and ...`.
*Proposed:* `where` leaves out a row where a field it compares is missing, and says so when it compiles (`where leaves out missing band`).

*Proposed:* give a subset a name once, instead of writing the same `where` eight times:

```
drug = trial where group == "drug"           // a view: which rows, not a copy. Memory: room for as many row numbers as trial has
stats.mean(drug.bp)
```

## 3. Compute a column for every row

```
SPSS    COMPUTE bmi = weight / height ** 2.
R       trial$bmi <- trial$weight / trial$height^2
pandas  trial["bmi"] = trial.weight / trial.height ** 2
Plexi   trial.bmi = trial.weight / (trial.height * trial.height)      // runs today: the whole column, on all cores
        each trial as p { bmi = weight / (height * height) }           // the same, as a loop that any core can take
```

Missing goes through: a missing weight gives a missing bmi, as in SPSS and R. *Proposed:* `height^2` (or `height²`) for a power.

## 4. Recode

```
SPSS    RECODE age (LO THRU 17 = 'child') (18 THRU 64 = 'adult') (65 THRU HI = 'senior') (MISSING = SYSMIS) INTO band.
R       trial$band <- cut(trial$age, c(-Inf, 17, 64, Inf), labels = c("child", "adult", "senior"))
Plexi   table.label("band", "child")                // VALUE LABELS: band is words, and these are its words
        table.label("band", "adult")
        table.label("band", "senior")
        each trial as p { band = band_of(age) }

        def band_of(float age) -> int {
            out = table.missing_whole
            choose {
                when table.is_missing(age) { }
                when age < 18 { out = table.code("child") }
                when age < 65 { out = table.code("adult") }
                otherwise { out = table.code("senior") }
            }
            return out
        }
```

`choose` is RECODE already: the first `when` that holds wins, and `otherwise` is ELSE. *Proposed:* the same as one expression, where the
words need no `table.code` and missing has its own line:

```
trial.band = recode trial.age {
    missing:    missing
    below 18:   "child"
    18 to 64:   "adult"
    otherwise:  "senior"
}
```

## 5. Missing values: what each statistic does with them, said at the line

```
SPSS    DESCRIPTIVES age bmi.        (N is valid cases; missing are left out, and the output says how many)
R       mean(x, na.rm = TRUE)        (without na.rm the answer is NA)
Plexi   it = table.describe(trial.bp)         n, missing, mean, sd, min and max of what is not missing
        table.count_missing(trial.bp)
        stats.mean(trial.bp where not table.is_missing(bp))
        table.group_by("group", trial.group, trial.score)     rows, valid, mean, sd, min and max by group, missing left out
```

- `stats.mean(trial.bp)` with a missing in it is `nan`: never a number by accident, as R's `NA`.
- Leaving them out is said at the line, with `where not table.is_missing(bp)`, or by asking for `describe`, which gives `n` and `missing` side by side.
- `table.is_missing(x)` works for float, double and int (words and whole numbers).

*Proposed:* `mean(trial.bp skipping missing)`, and a compiler note when a column that can be missing goes into a statistic that does not skip.

## 6. Group and summarise

```
SPSS    MEANS score BY group.          or  AGGREGATE /BREAK=group /mean_score=MEAN(score).
R       aggregate(score ~ group, trial, mean)      or  tapply(trial$score, trial$group, mean)
pandas  trial.groupby("group").score.agg(["count", "mean", "std"])
Plexi   table.group_by("group", trial.group, trial.score)
        in order table.groups as g { ... g.key, g.rows, g.valid, g.mean, g.sd, g.min, g.max ... }
        table.write_groups("by_group.csv")
```

Groups come ordered by key, words by their letters (not by the order first seen). Each group adds its own rows in order, so the answer is the
same on one core or all. *Proposed:* `mean(trial.score by group)`, giving one row per group:

```
by_group = mean(trial.score by group)        // a table: group, rows, valid, mean
```

## 7. Merge two tables on a key

```
SPSS    MATCH FILES /FILE=* /TABLE='sites.sav' /BY site.
R       merge(trial, sites, by = "site", all.x = TRUE)
pandas  trial.merge(sites, on="site", how="left")
Plexi   table.join(trial.site, sites.site)            inner: table.pairs, a left and a right row with the same key
        table.join_left(trial.site, sites.site)       every left row, right -1 where sites.csv has no such site
        in order table.pairs as p {
            region = table.missing_whole
            when p.right >= 0 { region = sites.(p.right).region }
            trial.(p.left).region = region
        }
```

Word keys match across files, because the same word is the same number in every file. A missing key has no partner.
*Proposed:* `trial.region = sites.region at site` (a lookup by key, as one line, with missing where there is none).

## 8. Sort

```
SPSS    SORT CASES BY score (D).
R       trial[order(-trial$score), ]
Plexi   sorting.down(trial.score, into order)       the row numbers, highest first; sorting.up for lowest first
        sorting.sort_rows(patient, score_before, trial, into order)      by a function of your own
```

The order is the same on every machine. *Proposed:* `sort trial by score down`, into memory said up front.

## 9. Crosstab (pivot)

```
SPSS    CROSSTABS group BY band /STATISTICS=CHISQ.
R       chisq.test(table(trial$group, trial$band))
Plexi   table.cross("group", trial.group, "band", trial.band)
        table.crossed: row, column, count and expected, every pair, also 0. table.cross_rows, table.cross_columns
        stats.chance_squares(table.cross_squares, as_float(table.cross_left))          the p of the chi-square
```

The names say if the keys are words, so they are ordered by their letters. Rows where one of the two is missing are left out, as in SPSS.
*Proposed:* `count(trial by group and band)` gives the same table, and `pivot` turns it into one column per band.

## What changed

| | before | now |
|---|---|---|
| a word in a `where` | `group == 0`, and 0 is whatever word came first | `group == "drug"`, in both compilers |
| a word written wrong | 0 rows | stops: no table that was read has this word |
| an empty cell | 0 | missing: `nan`, or `table.missing_whole` |
| SPSS missing codes | by hand | `table.missing("age", "99")` |
| a column not in the file | stops | `table.worked_out("bmi")` |
| new words for a recode | not possible | `table.label("band", "child")`, written as words |
| describe | five calls | `table.describe(x)`: n, missing, mean, sd, min, max |
| groups | mean with missing in it | `valid` and `sd`, missing left out |
| merge | inner join only | `join_left` |
| crosstab | by hand | `table.cross`, with chi-square |
