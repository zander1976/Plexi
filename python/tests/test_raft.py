"""./plexi test raft     Five machines agree on one log while a made-up network loses, doubles and holds back their parcels,
machines fall over and the network is cut in two (packages/cluster, examples/raft). The same seed is the same run, everywhere."""
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import play
import selfhost
import vm
from compiler import middle, read_files, understand

HERE = selfhost.HERE


def run_example():
    with tempfile.TemporaryDirectory() as folder:
        program = play.build_plain(read_files(HERE / "examples/raft"), "raft", Path(folder), HERE / "examples/raft")
        done = subprocess.run([program], cwd=folder, capture_output=True, text=True, timeout=600)
        return done.stdout + done.stderr


def network(body, seed=3, faults="0.15, 0.05, 8, 0.003, 0.004"):
    """A small program of only the network: every machine sends one parcel to the next one, every step. What it saves, as ints"""
    main = f"""use cluster
layout machine {{ int got }}
memory {{
    machines = room for 5 machine
    out = room for 4000 byte
}}
def write(int x) {{ add x as int to out }}
def start() {{
    cluster.begin({seed}, 5)
    cluster.faults({faults})
    count k from 1 to 5 {{ add machine(0) to machines }}
{body}
    save out to "out" otherwise {{ stop "cannot save" }}
}}
def steps(int many) {{
    count step from 1 to many {{
        cluster.deliver()
        each machines as me at i {{
            when cluster.is_up(i) {{
                in order cluster.arrived as p where p.to == i {{ got = got + 1 }}
                add parcel(1, i, rest(i + 1, 5), cluster.now, 0, 0, 0, 0, 0, 0) to cluster.outbox
            }}
        }}
        cluster.send()
    }}
}}
"""
    source = {"main": main, "cluster": (HERE / "packages/cluster/cluster.plexi").read_text()}
    with tempfile.TemporaryDirectory() as folder:
        vm.Machine(middle.lower(understand(source)), home=Path(folder), saves=True).call("start")
        out = (Path(folder) / "out").read_bytes()
    return struct.unpack(f"<{len(out) // 4}i", out)


class Raft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.said = run_example()

    def test_it_holds(self):
        """200 seeds with everything that can go wrong in a network: after every step one leader a term, logs that agree, and committed values
        that never change. And when the network is calm again, a leader, new values, and everybody has them"""
        self.assertIn("as it should be: 200 of 200 fine", self.said)
        sent, lost, twice = map(int, re.search(r"parcels sent (\d+), lost (\d+), twice (\d+)", self.said).groups())
        self.assertGreater(lost / sent, 0.15)           # lost on the way, at a cut, or at a machine that was down
        self.assertGreater(twice / sent, 0.015)       # 5% of what was not lost, and none in the calm time at the end
        falls, cuts = map(int, re.search(r"fell over (\d+) times, the network was cut (\d+) times", self.said).groups())
        self.assertGreater(falls, 1000)
        self.assertGreater(cuts, 200)

    def test_mistakes_are_found_and_played_again(self):
        """Two mistakes put in on purpose: a voter that says yes twice, and figure 8 of the Raft paper. A seed finds each, and plays it again"""
        self.assertIn("seed 4 went wrong at step 29: two leaders in one term", self.said)
        self.assertIn("seed 1063 went wrong at step 1112: a committed value changed", self.said)
        self.assertEqual(self.said.count("the same, to the last parcel"), 2)
        self.assertNotIn("different!", self.said)

    def test_the_slow_machine_plays_the_same(self):
        """The trail of a run in C is the trail of the same seed in the slow machine"""
        trails = re.findall(r"the same, to the last parcel \(trail (-?\d+)\)", self.said)
        for (seed, mistake), trail in zip(((4, 1), (1063, 2)), trails):
            said = subprocess.run([sys.executable, str(HERE / "python/vm.py"), str(HERE / "examples/raft"), f"run({seed}, {mistake})", "trail_now()"],
                                  capture_output=True, text=True, cwd=HERE).stdout
            self.assertIn(f"it gives back {trail}", said, said[-500:])


class Network(unittest.TestCase):
    def test_the_same_seed_is_the_same_run(self):
        once = network("    steps(400)\n    write(cluster.trail)\n    write(cluster.lost_all)")
        again = network("    steps(400)\n    write(cluster.trail)\n    write(cluster.lost_all)")
        other = network("    steps(400)\n    write(cluster.trail)\n    write(cluster.lost_all)", seed=4)
        self.assertEqual(once, again)
        self.assertNotEqual(once[0], other[0])
        self.assertGreater(once[1], 0)

    def test_calm(self):
        """Without trouble every parcel arrives one step later, and nothing gets lost"""
        told = network("    cluster.calm()\n    steps(100)\n    write(cluster.sent_all)\n    write(cluster.lost_all)\n    write(cluster.twice_all)\n"
                       "    in order machines as it { write(it.got) }")
        self.assertEqual(told[:3], (500, 0, 0))
        self.assertEqual(told[3:], (99,) * 5)          # what was sent in the last step is still on its way

    def test_trouble(self):
        """Lost, twice, late, and machines that fall over: about as often as was asked"""
        told = network("    steps(3000)\n    write(cluster.sent_all)\n    write(cluster.lost_all)\n    write(cluster.twice_all)\n    write(cluster.falls_all)",
                       faults="0.2, 0.1, 5, 0.001, 0.0")
        sent, lost, twice, falls = told
        self.assertAlmostEqual(twice / (sent - lost), 0.1, delta=0.02)
        self.assertGreater(lost / sent, 0.2)
        self.assertGreater(falls, 5)


if __name__ == "__main__":
    unittest.main()
