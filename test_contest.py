"""python3 test_contest.py     does every recipe keep its contract, is a wrong one thrown out, and does a team stay within what it may use?"""
import random
import tempfile
import unittest
from pathlib import Path

import contestants
from contest import GOALS, Contest, Team
from contestants import PROBLEMS


def fresh(problem, size, place):
    contest = Contest(PROBLEMS[problem], size, say=lambda _: None)
    contest.patience, contest.turns, contest.place = 61, 6, Path(place)
    return contest


class Contracts(unittest.TestCase):
    def every_recipe(self, problem, sizes, many):
        """Any genes at all have to give a program that is right, for everything that can go in. Also what does not fit nicely."""
        for size in sizes:
            with tempfile.TemporaryDirectory() as place:
                contest, luck = fresh(problem, size, place), random.Random(size)
                contest.try_all([contest.problem.any_recipe(luck, size) for _ in range(many)] + contest.problem.guests())
                self.assertEqual({contest.words(contest.recipes[k]): why for k, why in contest.wrong.items()}, {}, size)
                for key, program in contest.programs.items():
                    for kind in contest.problem.kinds:
                        self.assertIsInstance(contest.time(program, kind), tuple, (contest.time(program, kind), key, kind, size))

    def test_sort(self):
        self.every_recipe("sort", (1, 2, 3, 65, 1000, 4099), 20)

    def test_way(self):
        self.every_recipe("way", (2, 3, 17, 40), 24)

    def test_pull(self):
        self.every_recipe("pull", (16, 500), 12)

    def test_cheaters(self):
        """In order, but not the same list. The same list, but not in order. One that never ends. And a way that is only nearly the shortest."""
        cheats = {"sort": {"zeros": "def sort() { each list as me { is = 0 } }", "lazy": "def sort() { each list as me { is = me.is } }",
                           "endless": "def sort() { i = 0\n repeat until i < 0 { i = 0 } }"},
                  "way": {"all_beer": "def way() { each map as me { far = 0 } }", "too_far": "def way() { each map as me { far = nowhere\n when ground == beer { far = 0 } } }"},
                  "pull": {"half": "def pull() { each all as me { speed = me.speed + pulled(me.place) * 0.0005\n place = me.place + speed * 0.01 } }"}}
        real = contestants.HERE
        for problem, ways in cheats.items():
            with tempfile.TemporaryDirectory() as place:
                (Path(place) / f"contest/ways/{problem}").mkdir(parents=True)
                (Path(place) / f"contest/{problem}.tiny").write_text((real / f"contest/{problem}.tiny").read_text())
                for name, code in ways.items():
                    (Path(place) / f"contest/ways/{problem}/{name}.tiny").write_text(code)
                contestants.HERE = Path(place)
                try:
                    contest = fresh(problem, 50, place)
                    contest.patience = 3
                    contest.try_all([{"own": name} for name in ways])
                finally:
                    contestants.HERE = real
                self.assertEqual({contest.recipes[k]["own"]: why for k, why in contest.wrong.items()},
                                 {name: "far too slow" if name == "endless" else "breaks the contract" for name in ways})

    def test_team(self):
        """Three programs at the same moment. All of them stay right, and the team uses no more than it may."""
        with tempfile.TemporaryDirectory() as place:
            contests = []
            for problem, size in (("sort", 3000), ("way", 48), ("pull", 200)):
                contest, luck = fresh(problem, size, place), random.Random(1)
                contest.try_all([contest.problem.any_recipe(luck, size) for _ in range(10)])
                contests.append(contest)
            for goal, cores in (("time", 6), ("work", 4)):
                team = Team(contests, cores, 1e15, goal, say=lambda _: None)
                best, alone, many = team.search(Path(tempfile.mkdtemp(dir=place)))
                self.assertLessEqual(team.of(best, "cores"), cores)
                self.assertLessEqual(team.of(best, "gpu"), 1)
                self.assertLessEqual(team.score(team.known[best]), min(team.score(f) for t, f in team.known.items() if team.fits(t) and t in team.known) * 1.0001)

    def test_winners(self):
        """Each winner is the best at what it won, and stands in the list of those that are not worse in every way."""
        with tempfile.TemporaryDirectory() as place:
            contest, luck = fresh("sort", 5000, place), random.Random(4)
            contest.try_all([contest.problem.any_recipe(luck, 5000) for _ in range(20)])
            for goal in GOALS:
                best = contest.known[contest.best(goal)]
                self.assertTrue(all(GOALS[goal](best) <= GOALS[goal](other) for other in contest.known.values()))
            self.assertIn(contest.best("fastest"), contest.front())
            self.assertEqual(contest.known[contest.best("one core")]["cores"], 1)


if __name__ == "__main__":
    unittest.main()
