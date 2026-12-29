"""python3 test_contest.py     does every recipe keep the contract, and is a wrong one thrown out?"""
import tempfile
import unittest
from pathlib import Path

import contest
from contest import KINDS, Contest


class Sorting(unittest.TestCase):
    def contest(self, length, kind="any"):
        found = Contest(length, kind, say=lambda _: None)
        found.patience, found.turns = 30, 12
        return found

    def test_every_recipe(self):
        """Any genes at all have to give a program that is right, for all kinds of lists. Also lists that do not fit nicely."""
        for length in (1, 2, 3, 65, 1000, 4099):
            contestants = self.contest(length)
            with tempfile.TemporaryDirectory() as place:
                contestants.place = Path(place)
                recipes = [contestants.any_recipe() for _ in range(14)] + [{"method": "net"}, {"method": "own", "name": "one_read"}]
                contestants.scores(recipes)
                self.assertEqual(contestants.wrong, {}, length)
                for recipe in recipes:
                    for kind in KINDS:
                        self.assertIsInstance(contestants.time(contestants.programs[contestants.key(recipe)], kind), float, (recipe, kind, length))

    def test_cheaters(self):
        """In order, but not the same list. The same list, but not in order. And one that never ends."""
        cheats = {"zeros": "def sort() { each list as me { is = 0 } }", "lazy": "def sort() { each list as me { is = me.is } }",
                  "one_lost": "def sort() { sorted_mostly() }\ndef sorted_mostly() { count k below LENGTH { count i below LENGTH - 1 {\n j = i + 1\n a = list.i.is\n b = list.j.is\n"
                              " when b < a {\n list.i.is = b\n list.j.is = a } } }\n list.0.is = list.1.is }",
                  "endless": "def sort() { i = 0\n repeat until i < 0 { i = 0 } }"}
        real, contestants = contest.HERE, self.contest(50)
        contestants.patience = 3
        with tempfile.TemporaryDirectory() as place:
            contestants.place = Path(place)
            (Path(place) / "contest/ways").mkdir(parents=True)
            (Path(place) / "contest/sort.tiny").write_text((real / "contest/sort.tiny").read_text())
            for name, code in cheats.items():
                (Path(place) / f"contest/ways/{name}.tiny").write_text(code)
            contest.HERE = Path(place)
            try:
                contestants.scores([{"method": "own", "name": name} for name in cheats])
            finally:
                contest.HERE = real
        self.assertEqual({words: why for words, why in contestants.wrong.values()},
                         {"zeros.tiny": "breaks the contract", "lazy.tiny": "breaks the contract", "one_lost.tiny": "breaks the contract", "endless.tiny": "far too slow"})


if __name__ == "__main__":
    unittest.main()
