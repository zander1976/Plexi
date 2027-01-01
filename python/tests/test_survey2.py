"""./plexi test survey2     data the way a statistician thinks (docs/DATA.md): words by their word, missing values, recode, group, merge, crosstab, and examples/survey2 against Python"""
import csv
import math
import random
import shutil
import statistics
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import CompileError, read_files

HERE = Path(__file__).resolve().parent.parent.parent


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def run(source, files=None):
    """What a program says, in a folder with these files"""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        for name, text in (files or {}).items():
            (folder / name).write_text(text)
        (folder / "main.plexi").write_text(source)
        program = play.build_plain(read_files(folder), "it", folder / "built", folder, ["-fsanitize=address,undefined"])
        done = subprocess.run([program], cwd=folder, capture_output=True, text=True)
        back = (folder / "back.csv").read_text() if (folder / "back.csv").exists() else ""
        return done.stdout, done.stderr, back


TRIAL = """use table
use stats
layout patient { int id, int group, float bp, float age }
memory {
    trial = room for 100 patient, packed by field
    out = room for 4000 byte
}
def start() {
    table.missing("age", "-9")
    table.read("t.csv", patient, into trial)
    n = count(trial where group == "drug")
    m = stats.mean(trial.bp where group == "drug" and not table.is_missing(bp))
    add "${n} ${m, 2} ", newline to out
    it = table.describe(trial.age)
    add "${it.n} ${it.missing} ${it.mean, 3} ${it.sd, 3} ${it.min, 1} ${it.max, 1}", newline to out
    add "${table.count_missing(trial.bp)}", newline to out
    table.write("back.csv", patient, trial)
    save out to "said.txt" otherwise { stop "no" }
    load out from "said.txt" otherwise { stop "no" }
}
"""


def said_of(source, files):
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        for name, text in files.items():
            (folder / name).write_text(text)
        (folder / "main.plexi").write_text(source)
        program = play.build_plain(read_files(folder), "it", folder / "built", folder, ["-fsanitize=address,undefined"])
        done = subprocess.run([program], cwd=folder, capture_output=True, text=True)
        said = (folder / "said.txt").read_text() if (folder / "said.txt").exists() else ""
        back = (folder / "back.csv").read_text() if (folder / "back.csv").exists() else ""
        return said, done.stderr, back


class Words(unittest.TestCase):
    def test_the_order_of_the_file_does_not_matter(self):
        """group == "drug" finds the drug rows, whichever word comes first in the file. Numbered in the order first seen, the labels would swap"""
        luck = random.Random(5)
        rows = [(i, luck.choice(["drug", "placebo"]), luck.choice([round(luck.uniform(100, 160), 1), ""]), luck.choice([luck.randrange(20, 80), -9, "", "NA"])) for i in range(1, 60)]
        drug = [float(bp) for _, g, bp, _ in rows if g == "drug" and bp != ""]
        ages = [float(a) for *_, a in rows if a not in (-9, "", "NA")]
        wanted = f"{sum(1 for r in rows if r[1] == 'drug')} {statistics.mean(drug):.2f} \n{len(ages)} {len(rows) - len(ages)} {statistics.mean(ages):.3f} " \
                 f"{statistics.stdev(ages):.3f} {min(ages):.1f} {max(ages):.1f}\n{sum(1 for r in rows if r[2] == '')}\n"
        for order in (rows, sorted(rows, key=lambda r: r[1]), sorted(rows, key=lambda r: r[1], reverse=True)):
            with self.subTest(first=order[0][1]):
                text = "id,group,bp,age\n" + "".join(f"{i},{g},{bp},{a}\n" for i, g, bp, a in order)
                said, wrong, back = said_of(TRIAL, {"t.csv": text})
                self.assertEqual(wrong, "")
                self.assertEqual(said, wanted)
                lines = back.splitlines()
                self.assertEqual(lines[0], "id,group,bp,age")
                for line, (i, g, bp, a) in zip(lines[1:], order):       # missing goes out as an empty cell, also a code
                    self.assertEqual(line, f"{i},{g},{bp if bp == '' else f'{bp:g}'},{'' if a in (-9, '', 'NA') else a}")

    def test_a_word_written_wrong_stops(self):
        said, wrong, _ = said_of(TRIAL.replace('where group == "drug")', 'where group == "Drug")', 1), {"t.csv": "id,group,bp,age\n1,drug,120,30\n"})
        self.assertIn("no table that was read has this word", wrong)

    def test_without_table(self):
        with self.assertRaisesRegex(CompileError, "a word column is an int"):
            play.build_plain({"main": "layout p { int group }\nmemory { ps = room for 10 p }\ndef start() {\n    n = count(ps where group == \"drug\")\n}\n"}, "it", Path(tempfile.mkdtemp()) / "b")

    def test_join_left_and_cross(self):
        source = """use table
layout one { int site, int sex }
layout place { int site, float beds }
memory {
    ones = room for 100 one
    places = room for 10 place
    out = room for 4000 byte
}
def start() {
    table.read("a.csv", one, into ones)
    table.read("b.csv", place, into places)
    table.join_left(ones.site, places.site)
    in order table.pairs as p { add "${p.left}:${p.right} " to out }
    add newline to out
    table.cross("site", ones.site, "sex", ones.sex)
    in order table.crossed as c { add "${c.count} " to out }
    add "${table.cross_rows} ${table.cross_columns} ${table.cross_squares, 4} ${table.cross_left}", newline to out
    save out to "said.txt" otherwise { stop "no" }
}
"""
        a = [("Perth", "f"), ("Carp", "m"), ("Perth", "m"), ("", "f"), ("Almonte", "f"), ("Perth", "f"), ("Carp", "")]
        b = [("Perth", 3), ("Almonte", 2), ("Perth", 9)]
        said, wrong, _ = said_of(source, {"a.csv": "site,sex\n" + "".join(f"{s},{x}\n" for s, x in a), "b.csv": "site,beds\n" + "".join(f"{s},{n}\n" for s, n in b)})
        self.assertEqual(wrong, "")
        pairs = []
        for i, (s, _) in enumerate(a):
            found = [j for j, (t, _) in enumerate(b) if s and s == t]
            pairs += [f"{i}:{j}" for j in found] or [f"{i}:-1"]
        kept = [(s, x) for s, x in a if s and x]
        sites, sexes = sorted({s for s, _ in kept}), sorted({x for _, x in kept})
        counts = [[sum(1 for k in kept if k == (s, x)) for x in sexes] for s in sites]
        n = len(kept)
        chi = sum((counts[r][c] - sum(counts[r]) * sum(row[c] for row in counts) / n) ** 2 / (sum(counts[r]) * sum(row[c] for row in counts) / n)
                  for r in range(len(sites)) for c in range(len(sexes)))
        first, second = said.splitlines()
        self.assertEqual(first.split(), pairs)
        self.assertEqual(second.split()[:-4], [str(c) for row in counts for c in row])
        self.assertEqual(second.split()[-4:-2], [str(len(sites)), str(len(sexes))])
        self.assertAlmostEqual(float(second.split()[-2]), chi, places=3)
        self.assertEqual(int(second.split()[-1]), (len(sites) - 1) * (len(sexes) - 1))


class Survey2(unittest.TestCase):
    """examples/survey2: an SPSS job end to end, against the same worked out in Python from trial.csv and sites.csv"""

    @classmethod
    def setUpClass(cls):
        cls.folder = Path(tempfile.mkdtemp())
        for name in ("trial.csv", "sites.csv"):
            shutil.copy(HERE / "examples/survey2" / name, cls.folder / name)
        program = play.build_plain(read_files(HERE / "examples/survey2"), "it", cls.folder / "built", cls.folder, [])
        done = subprocess.run([program], cwd=cls.folder, capture_output=True, text=True)
        cls.said, cls.wrong = done.stdout, done.stderr
        rows = list(csv.DictReader((cls.folder / "trial.csv").read_text().splitlines()))
        number = lambda s, codes=(): math.nan if s in ("", "NA", *codes) else float(s)
        for r in rows:
            r["age"] = number(r["age"], ("99",))
            r["satisfied"] = number(r["satisfied"], ("9",))
            r["weight"], r["height"], r["score"] = number(r["weight"]), number(r["height"]), number(r["score"])
            r["bmi"] = f32(f32(r["weight"]) / f32(f32(r["height"]) * f32(r["height"])))
            r["band"] = "" if math.isnan(r["age"]) else "child" if r["age"] < 18 else "adult" if r["age"] < 65 else "senior"
        cls.rows = rows
        cls.regions = {row["site"]: row["region"] for row in csv.DictReader((cls.folder / "sites.csv").read_text().splitlines())}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder)

    def line(self, begins):
        found = [line for line in self.said.split("CROSSTABS")[0].splitlines() if line.startswith(begins)]
        self.assertEqual(len(found), 1, begins)
        return found[0].split()

    def test_no_complaints(self):
        self.assertEqual(self.wrong, "")

    def test_descriptives(self):
        for name in ("age", "bmi", "score", "satisfied"):
            xs = [r[name] for r in self.rows if not math.isnan(r[name])]
            wanted = [name, str(len(xs)), str(len(self.rows) - len(xs))] + [f"{v:.2f}" for v in (statistics.mean(xs), statistics.stdev(xs), min(xs), max(xs))]
            self.assertEqual(self.line("  " + name + " "), wanted)

    def test_means_and_t(self):
        adults = [r for r in self.rows if r["band"] in ("adult", "senior")]
        self.assertEqual(self.line("MEANS score BY group")[-1], str(len(adults)))
        scores = {}
        for group in ("drug", "placebo"):
            xs = [r["score"] for r in adults if r["group"] == group and not math.isnan(r["score"])]
            scores[group] = xs
            self.assertEqual(self.line("  " + group + " ")[:5], [group, str(sum(1 for r in adults if r["group"] == group)), str(len(xs)), f"{statistics.mean(xs):.2f}", f"{statistics.stdev(xs):.2f}"])
        a, b = scores["drug"], scores["placebo"]
        va, vb = statistics.variance(a) / len(a), statistics.variance(b) / len(b)
        t = (statistics.mean(a) - statistics.mean(b)) / math.sqrt(va + vb)
        df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
        said = self.line("  difference")
        self.assertEqual(said[1], f"{statistics.mean(a) - statistics.mean(b):.2f}")
        self.assertAlmostEqual(float(said[3]), t, places=2)
        self.assertAlmostEqual(float(said[5]), df, places=0)

    def test_regions(self):
        groups = {}
        for r in self.rows:
            groups.setdefault(self.regions.get(r["site"], "missing"), []).append(r["score"])
        for region, xs in groups.items():
            valid = [x for x in xs if not math.isnan(x)]
            self.assertEqual(self.line("  " + region + " ")[:4], [region, str(len(xs)), str(len(valid)), f"{statistics.mean(valid):.2f}"])

    def test_cross(self):
        kept = [r for r in self.rows if r["band"]]
        bands = sorted({r["band"] for r in kept})
        block = self.said.split("CROSSTABS group BY band\n")[1].splitlines()
        self.assertEqual(block[0].split(), bands)
        for line, group in zip(block[1:3], ("drug", "placebo")):
            self.assertEqual(line.split(), [group] + [str(sum(1 for r in kept if r["group"] == group and r["band"] == band)) for band in bands])

    def test_clean_file(self):
        lines = list(csv.reader((self.folder / "clean.csv").read_text().splitlines()))
        self.assertEqual(lines[0], ["id", "site", "group", "sex", "age", "weight", "height", "score", "satisfied", "bmi", "band", "region"])
        adults = [r for r in self.rows if r["band"] in ("adult", "senior")]
        self.assertEqual([line[0] for line in lines[1:]], [r["id"] for r in adults])
        for line, r in zip(lines[1:], adults):
            self.assertEqual(line[10:], [r["band"], self.regions.get(r["site"], "")])
            self.assertEqual(line[4], "" if math.isnan(r["age"]) else f"{r['age']:g}")
            self.assertEqual(line[8], "" if math.isnan(r["satisfied"]) else f"{r['satisfied']:g}")
            self.assertEqual(f32(float(line[9])) if line[9] else "", "" if math.isnan(r["bmi"]) else r["bmi"])


if __name__ == "__main__":
    unittest.main()
