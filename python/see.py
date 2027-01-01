"""See inside the slow machine while it runs: for a model (an AI, or evolve) that looks for what to rethink, and for you.

./plexi see PROGRAM "start()" "learn()"     run these on the slow machine, and tell about the last one
    --json              all of it as one JSON, for a program or a model. Without it, a short text
    --cores 6           how many cores the rows of an `each` may use (6 if not said)
    --gpu               pretend that what can go to the GPU goes there
    --pack list by field    another packing, without compiling again
    --from 1000000      the window of steps that is written down begins after this many steps (0 if not said)
    --order 400         how many steps the window has, one by one
    --no-try            do not try what it says to rethink. Without this, it tries changes of packing and says what they did
    --live 5000000      while it runs, a line of JSON every this many steps. A line `stop` on stdin stops it

What it gives (see docs/REFERENCE.md, "See inside"):
    functions   time and steps by function
    lines       the lines that take the time, and why: work, memory, wrong guesses, waiting for a number
    order       the steps of the window as they ran, as runs of one line on one core, with the row of the `each`
    eaches      every `each`: how often, rows, how long it took, how long cores waited at its end, what it reads and writes,
                and if it has to wait for the one before it
    walks       how each line goes through memory: in order, or jumping, and by how many bytes
    rethink     what to change, the best first, with the reason, the line, and what trying it did
"""
import json
import select
import sys
from collections import Counter, defaultdict

import ctypes as c

import vm
from compiler import CompileError
from vm import COUNTS, OPS, Machine, Wrong, calls_of, in_ns, load, source_line

NAMES = {i: n for n, i in OPS.items()}
READS = {"get"}
WRITES = {"put", "spill", "append", "setcount", "reset", "copy", "addtext", "load", "landed"}


class Seer:
    """A machine with eyes: it writes down the order of steps, every touch of memory in a window, and what each `each` cost."""

    def __init__(self, program, sources, calls, cores=6, gpu=False, pack=(), start=0, order=400, touches=200_000, home=".", saves=False):
        self.program, self.sources, self.calls = program, sources, calls
        self.options = dict(cores=cores, gpu=gpu, pack=dict(pack), start=start, order=order, touches=touches, home=home)
        self.machine = m = Machine(program, cores, gpu, dict(pack), fetches=touches, sources=sources, home=home, saves=saves)
        for name, values in calls[:-1]:
            m.call(name, *values)
        m.forget()
        m.m.log_all = 1
        self.trace = (vm.SeenC * max(1, order))()
        self.waits = (c.c_int64 * (4 * len(m.steps)))()
        self.of_step = (c.c_int64 * (2 * len(m.steps)))()
        m.keep += [self.trace, self.waits, self.of_step]
        m.m.of_step = c.cast(self.of_step, c.c_void_p)
        m.m.trace, m.m.trace_room, m.m.trace_from, m.m.trace_count = c.cast(self.trace, c.c_void_p), order, start, 0
        m.m.each_waits = c.cast(self.waits, c.c_void_p)
        m.begin(calls[-1][0], *calls[-1][1])
        self._joined = None
        self.function_of_line = {}
        for at, s in enumerate(m.steps):
            self.function_of_line.setdefault(s[5], m.function_at(at))
        self.result = None

    def run(self, steps=1 << 62):
        more = self.machine.run(steps)
        if not more:
            m = self.machine
            self.result = [vm.number(m.values[m.results[m.running.name] + k], kind) for k, kind in enumerate(m.running.returns)]
        return more

    # Places in words

    def place(self, line_index):
        file, line = self.machine.where_of.get(line_index, ("", 0))
        return f"{file}:{line}" if line else "made by plexi"

    def shown(self, function):
        f = self.program.functions.get(function)
        return f.shown if f else function

    def code(self, line_index):
        file, line = self.machine.where_of.get(line_index, ("", 0))
        return source_line(self.sources, file, line)

    # What the program says it does, before it runs

    def touches_of_functions(self):
        """{function: (memories read, memories written)}, with what the functions it calls do too."""
        mine = {}
        column_memory = {name: self.machine.columns[i][5] for name, i in self.machine.column.items()}
        memory_name = {index: name for name, (index, _, _) in self.machine.memories.items()}
        for f in self.program.functions.values():
            reads, writes, calls = set(), set(), set()
            for s in f.steps:
                if s.op in READS and s.args[0] in column_memory:
                    reads.add(memory_name[column_memory[s.args[0]]])
                elif s.op in ("put", "spill") and s.args[0] in column_memory:
                    writes.add(memory_name[column_memory[s.args[0]]])
                elif s.op in WRITES and s.args and s.args[0] in self.machine.memories:
                    writes.add(s.args[0])
                elif s.op in ("count", "part", "touching") and s.args[0] in self.machine.memories:
                    reads.add(s.args[0])
                elif s.op == "call":
                    calls.add(s.args[0])
            mine[f.name] = (reads, writes, calls)
        out = {}
        for name in mine:
            reads, writes, seen, todo = set(), set(), set(), [name]
            while todo:
                one = todo.pop()
                if one in seen or one not in mine:
                    continue
                seen.add(one)
                reads |= mine[one][0]
                writes |= mine[one][1]
                todo += mine[one][2]
            out[name] = (reads, writes)
        return out

    def eaches_in_source(self):
        """Every `each`, in the order of the steps: (vm step, function, memory, reads, writes)."""
        m, of_function = self.machine, self.touches_of_functions()
        column_memory = {name: m.columns[i][5] for name, i in m.column.items()}
        memory_name = {index: name for name, (index, _, _) in m.memories.items()}
        found = []
        for f in self.program.functions.values():
            open_, mine = [], []
            for s in f.steps:
                if s.op.startswith("each"):
                    open_.append({"memory": s.args[0], "label": s.args[1], "reads": set(), "writes": set()})
                elif s.op == "done" and open_:
                    mine.append(open_.pop())
                for one in open_:
                    if s.op in READS and s.args[0] in column_memory:
                        one["reads"].add(memory_name[column_memory[s.args[0]]])
                    elif s.op in ("put", "spill") and s.args[0] in column_memory:
                        one["writes"].add(memory_name[column_memory[s.args[0]]])
                    elif s.op in WRITES and s.args and s.args[0] in m.memories:
                        one["writes"].add(s.args[0])
                    elif s.op == "call" and s.args[0] in of_function:
                        one["reads"] |= of_function[s.args[0]][0]
                        one["writes"] |= of_function[s.args[0]][1]
            order = [at for at in range(m.starts[f.name], len(m.steps)) if m.function_at(at) == f.name and m.steps[at][0] == OPS["each"]]
            labels = [s.args[1] for s in f.steps if s.op.startswith("each")]
            by_label = {one["label"]: one for one in mine}
            for at, label in zip(order, labels):
                one = by_label[label]
                found.append((at, f.name, one["memory"], one["reads"], one["writes"]))
        return found

    # What happened

    def view(self, most=12, order_runs=60):
        m = self.machine
        s = m.summary()
        steps_of_line = {}
        for i, one in enumerate(m.of_line):
            if one.steps or one.reads:
                steps_of_line[i] = one
        lines = []
        whole = max(1, sum(r["time"] for r in s["lines"]))
        index_of = {where: i for i, where in m.where_of.items()}
        for r in s["lines"][:most]:
            i = index_of.get((r["file"], r["line"]))
            why = {"memory": r["for_far"], "big_cache": r["for_near"], "wrong_guesses": r["for_guess"], "waiting_for_a_number": r["for_write"]}
            why["work"] = max(0, r["time"] - sum(why.values()))
            lines.append({"at": f"{r['file']}:{r['line']}" if r["line"] else "made by plexi", "function": self.shown(self.function_of_line.get(i, "")),
                          "code": source_line(self.sources, r["file"], r["line"]), "share": round(r["time"] / whole, 4), "ns": r["time"], "steps": r["steps"],
                          "reads": r["reads"], "writes": r["writes"], "far": r["far"] + r["far_puts"], "wrong_guesses": r["guessed"],
                          "because": {k: round(v / max(1, r["time"]), 3) for k, v in why.items() if v > r["time"] * 0.02}})
        functions = defaultdict(lambda: {"ns": 0, "steps": 0, "far": 0, "wrong_guesses": 0})
        for r in s["lines"]:
            f = self.shown(self.function_of_line.get(index_of.get((r["file"], r["line"])), "?") or "?")
            one = functions[f]
            one["ns"] += r["time"]
            one["steps"] += r["steps"]
            one["far"] += r["far"] + r["far_puts"]
            one["wrong_guesses"] += r["guessed"]
        functions = [{"name": n, "share": round(v["ns"] / whole, 4), **v} for n, v in sorted(functions.items(), key=lambda p: -p[1]["ns"])]
        return {"program": self.calls[-1][0], "result": self.result, "ns": s["ns"], "steps": s["steps"], "cores": s["cores"],
                "reads": s["reads"], "writes": s["writes"], "far": s["far"] + s["far_puts"], "wrong_guesses": s["guessed"],
                "gpu": {"trips": s["gpu_trips"], "rows": s["gpu_rows"], "could_go": s["could_go_to_gpu"]},
                "functions": functions[:most], "lines": lines, "loops": self.loops(most), "order": self.order(order_runs), "eaches": self.eaches(),
                "walks": self.walks(most), "memory": s["memory"], "lines_brought": s["lines_brought"], "looks_at_all": s["looks_at_all"]}

    def loops(self, most):
        """The loops that ran most, the innermost first: the steps inside, how much of it on one core, what kind of steps, what they read and write."""
        m, ran = self.machine, self.of_step
        ends = []
        for at, (op, d, a, b, e, line) in enumerate(m.steps):
            if op in (OPS["go"], OPS["if"], OPS["unless"]) and b <= at:
                ends.append((b, at))
            elif op == OPS["each"] and b > at:
                ends.append((at + 1, b - 2))            # the rows: from after `each` to `done`
        found = []
        for first, last in ends:
            inner = not any(f > first and l <= last or f >= first and l < last for f, l in ends if (f, l) != (first, last))
            steps = sum(ran[2 * k] for k in range(first, last + 1))
            if not steps:
                continue
            alone = sum(ran[2 * k + 1] for k in range(first, last + 1))
            ops, reads, writes, places = Counter(), Counter(), Counter(), Counter()
            for k in range(first, last + 1):
                op, d, a, b, e, line = m.steps[k]
                name, n = NAMES[op], ran[2 * k]
                if name in ("more",) or not n:
                    continue
                ops[name] += n
                places[self.place(line)] += n
                if name == "get":
                    reads[m.columns[a][0]] += n
                elif name in ("put", "spill"):
                    writes[m.columns[a][0]] += n
            jumps = sum(1 for k in range(first, last + 1) if NAMES[m.steps[k][0]] in ("if", "unless", "go"))
            simple = inner and "call" not in ops and jumps <= 2 and not any(o in ops for o in ("divf", "div", "rest", "root"))
            found.append({"steps": steps, "on_one_core": round(alone / steps, 3), "innermost": inner, "c_does_several_at_once": simple, "each": m.steps[first - 1][0] == OPS["each"] if first else False,
                          "at": [p for p, _ in places.most_common(3)], "function": self.shown(m.function_at(first)), "vm_steps": [first, last],
                          "ops": dict(ops.most_common(8)), "reads": dict(reads.most_common(4)), "writes": dict(writes.most_common(4))})
        found.sort(key=lambda one: (-one["innermost"], -one["steps"]))
        whole = max(1, sum(ran[2 * k] for k in range(len(m.steps))))
        for one in found:
            one["share"] = round(one["steps"] / whole, 4)
        return found[:most]

    def order(self, most_runs):
        """The window, as runs: one line on one core, how many steps, which rows, what kind of steps, and how far memory was."""
        m, runs = self.machine, []
        for one in self.trace[:m.m.trace_count]:
            line = m.steps[one.step][5]
            op = NAMES[m.steps[one.step][0]]
            if runs and runs[-1]["_line"] == line and runs[-1]["core"] == one.core:
                r = runs[-1]
            else:
                if len(runs) == most_runs:
                    break
                r = {"_line": line, "at": self.place(line), "core": one.core, "rows": [], "steps": 0, "ops": Counter(), "far": 0, "from_ns": round(in_ns(one.retired))}
                runs.append(r)
            r["steps"] += 1
            r["ops"][op] += 1
            r["far"] += one.level >= 2
            if one.row >= 0 and (not r["rows"] or r["rows"][-1] != one.row):
                r["rows"].append(one.row)
        for r in runs:
            del r["_line"]
            r["ops"] = dict(r["ops"].most_common(5))
            rows = r["rows"]
            r["rows"] = rows if len(rows) <= 4 else [rows[0], rows[-1]]
        return {"from_step": m.m.trace_from, "steps_seen": m.m.trace_count, "runs": runs}

    def eaches(self):
        out, m = [], self.machine
        found = self.eaches_in_source()
        by_function = defaultdict(list)
        for at, function, memory, reads, writes in found:
            runs, rows, waited, took = self.waits[4 * at:4 * at + 4]
            one = {"at": self.place(m.steps[at][5]), "function": self.shown(function), "over": m.memories[memory][2].shown, "runs": runs, "rows": rows,
                   "ns": round(in_ns(took)), "waited_ns": round(in_ns(waited)), "reads": sorted(m.memories[r][2].shown for r in reads),
                   "writes": sorted(m.memories[w][2].shown for w in writes), "_reads": reads, "_writes": writes}
            by_function[function].append(one)
            out.append(one)
        joined = self.joined()
        for at, one in zip([f[0] for f in found], out):
            how = joined.get(m.where_of.get(m.steps[at][5]))
            if how:
                one["joined"] = how
        for mine in by_function.values():
            for before, one in zip(mine, mine[1:]):
                needs = sorted(m.memories[x][2].shown for x in (one["_reads"] & before["_writes"]) | (one["_writes"] & (before["_reads"] | before["_writes"])))
                one["after"] = f"{before['at']}, over {before['over']}"
                one["needs_the_one_before_for"] = needs
        for one in out:
            del one["_reads"], one["_writes"]
        return [one for one in out if one["runs"]]

    def joined(self):
        """{(file, line): what the C compiler does with this each}: eaches right behind each other that the cores wait for once (PLAN 21o)"""
        if not self.sources:
            return {}
        if self._joined is None:
            from compiler import understand
            from compiler.emit_c import JOIN_ROWS, Emitter
            emitter = Emitter(understand(self.sources), "x")
            emitter.source()
            self._joined = {}
            for file, run in emitter.joined:
                for k, (line, way) in enumerate(run):
                    how = f"in one pass with the one before, row by row" if way == JOIN_ROWS else "side by side with the ones before" if k else \
                        f"the first of {len(run)} that the cores wait for once"
                    self._joined[(file, line)] = how
        return self._joined

    def walks(self, most):
        """How lines go through memory in the window: for each line and column, how far each touch is from the one before on that core."""
        m = self.machine
        last, kinds = {}, defaultdict(lambda: {"touches": 0, "again": 0, "same_line": 0, "next": 0, "jumps": 0, "far": 0, "steps": Counter()})
        for f in m.log[:m.m.log_count]:
            name, kind, place, following, size, _ = m.columns[f.column]
            line = m.steps[f.step][5]
            address = place + f.row * following
            key = (line, f.column)
            k = kinds[key]
            k["touches"] += 1
            k["far"] += f.level >= 2
            before = last.get((key, f.core))
            if before is not None and before[1] == f.row:     # the same row again, as in me.health = me.health - 1
                k["again"] += 1
                continue
            last[(key, f.core)] = (address, f.row)
            if before is None:
                continue
            before = before[0]
            gap = address - before
            k["steps"][gap] += 1
            if abs(gap) < vm.LINE and gap // vm.LINE == 0 and address // vm.LINE == before // vm.LINE:
                k["same_line"] += 1
            elif abs(gap) <= vm.LINE:
                k["next"] += 1
            else:
                k["jumps"] += 1
        out = []
        for (line, column), k in sorted(kinds.items(), key=lambda p: -p[1]["touches"]):
            moved = max(1, k["same_line"] + k["next"] + k["jumps"])
            usual = k["steps"].most_common(1)[0][0] if k["steps"] else 0
            out.append({"at": self.place(line), "memory": m.columns[column][0].replace("_", ".", 1) if False else m.columns[column][0], "touches": k["touches"],
                        "in_order": round((k["same_line"] + k["next"]) / moved, 3), "jumps": round(k["jumps"] / moved, 3),
                        "usual_step_bytes": usual, "same_row_again": k["again"], "far": k["far"]})
        return out[:most * 3]

    # What to rethink

    def rethink(self, view, tries=True):
        out = []
        m = self.machine
        total = max(1, view["ns"])
        for line in view["lines"]:
            b, ns = line["because"], line["ns"]
            if line["share"] < 0.01:
                continue
            walks = [w for w in view["walks"] if w["at"] == line["at"]]
            if b.get("memory", 0) + b.get("big_cache", 0) > 0.2:
                waits = b.get("memory", 0) + b.get("big_cache", 0)
                jumping = [w for w in walks if w["jumps"] > 0.3]
                sparse = [w for w in walks if w["jumps"] <= 0.3 and abs(w["usual_step_bytes"]) > 8]
                if jumping:
                    how = "; ".join(f"{w['memory']} with steps of {w['usual_step_bytes']} bytes, {w['jumps']:.0%} jumps" for w in jumping[:3])
                    why, fix = f"it jumps through memory: {how}", "go through the other index on the inside, or pack it the other way round, so that neighbouring rows read neighbouring numbers"
                elif sparse:
                    how = "; ".join(f"{w['memory']} 4 bytes of every {abs(w['usual_step_bytes'])}" for w in sparse[:3])
                    why, fix = f"it reads in order, but only a little of what comes along: {how}", "pack it by field, so that what this line reads is together"
                else:
                    why, fix = "it reads in order already, and all that comes along", "fewer bytes (bits 8/2, a smaller kind), or more work for each number that is read"
                out.append({"at": line["at"], "what": "memory", "stake_ns": round(ns * waits), "why": f"{waits:.0%} of its time it waits for memory: {why}", "try": fix})
            if b.get("wrong_guesses", 0) > 0.2:
                out.append({"at": line["at"], "what": "jumps", "stake_ns": round(ns * b["wrong_guesses"]),
                            "why": f"{line['wrong_guesses']:,} wrong guesses where to go on: {b['wrong_guesses']:.0%} of its time",
                            "try": "choose between both answers without a jump (choose, or a mask), or sort the rows so that the same way comes together"})
            if b.get("waiting_for_a_number", 0) > 0.3:
                out.append({"at": line["at"], "what": "chain", "stake_ns": round(ns * b["waiting_for_a_number"] * 0.75),
                            "why": f"{b['waiting_for_a_number']:.0%} of its time each step waits for the one before, like a sum that goes one by one",
                            "try": "add up in 4 or 8 sums side by side and put them together at the end, or do 4 to 8 rows at once"})
            ops = Counter()
            for r in view["order"]["runs"]:
                if r["at"] == line["at"]:
                    ops.update(r["ops"])
            slow = sum(ops[o] for o in ("divf", "div", "rest", "root", "divd", "rootd"))
            if line["share"] > 0.05 and ops and slow / max(1, sum(ops.values())) > 0.05:
                out.append({"at": line["at"], "what": "slow steps", "stake_ns": round(ns * 0.3),
                            "why": f"{slow / sum(ops.values()):.0%} of its steps divide or take a root, and those take 3 to 10 times as long as a times",
                            "try": "if what it divides by is the same for many, times by one over it, worked out once. Else this is what that bend costs"})
        for one in view["eaches"]:
            if one["waited_ns"] > max(1, one["ns"]) * len(view["cores"]) * 0.1:
                free = one.get("needs_the_one_before_for") == []
                out.append({"at": one["at"], "what": "waiting cores", "stake_ns": round(one["waited_ns"] / max(1, len(view["cores"]))),
                            "why": f"the cores wait {vm.time_of(one['waited_ns'])} at the end, of {vm.time_of(one['ns'] * len(view['cores']))}: their rows are not the same work",
                            "try": "rows of the same work together, or smaller pieces handed out as cores are free"})
            if one.get("needs_the_one_before_for") == [] and one["runs"] and not one.get("joined", "").startswith(("side", "in one")):
                before = next((e for e in view["eaches"] if f"{e['at']}, over {e['over']}" == one["after"]), None)
                waited = before["waited_ns"] / max(1, len(view["cores"])) if before else 0
                out.append({"at": one["at"], "what": "needless wait", "stake_ns": round(waited),
                            "why": f"the each over {one['over']} does not read what the each before it ({one['after']}) writes, and does not write what that reads, but it begins only after all those rows are done",
                            "try": "let it begin while the one before still runs (PLAN 21o)"})
        for loop in view["loops"]:
            checks = loop["ops"].get("check", 0) / max(1, loop["steps"])
            if loop["innermost"] and loop["share"] > 0.05 and checks > 0.1:
                out.append({"at": ", ".join(loop["at"]), "what": "checks", "function": loop["function"], "stake_ns": round(total * loop["share"] * checks * 0.5),
                            "why": f"{checks:.0%} of the steps of a loop with {loop['share']:.0%} of all steps check that an index is inside its memory",
                            "try": "if the compiler can see that it stays inside (surely, PLAN 21j), those checks go"})
            if loop["innermost"] and loop["share"] > 0.05 and loop["on_one_core"] > 0.5 and len(view["cores"]) > 1:
                out.append({"at": ", ".join(loop["at"]), "what": "one core", "function": loop["function"],
                            "stake_ns": round(total * loop["share"] * loop["on_one_core"] * (1 - 1 / len(view["cores"]))),
                            "why": f"a loop in {loop['function']} with {loop['share']:.0%} of all steps runs on one core while the others wait"
                                   f" (it reads {', '.join(loop['reads']) or 'nothing from memory'}, writes {', '.join(loop['writes']) or 'nothing'})",
                            "try": "make it, or the loop that calls it, an `each`, so the rows go to all cores"
                                   + (". C does a loop this simple 4 to 8 at once and this machine does not, so the gain is smaller than the steps say" if loop["c_does_several_at_once"] else "")})
        cores = view["cores"]
        if len(cores) > 1 and max(cores) > 1.3 * max(1, min(cores)):
            out.append({"at": "", "what": "cores", "stake_ns": round(total * (1 - sum(cores) / len(cores) / max(cores))),
                        "why": f"steps by core: {', '.join(map(str, cores))}; the busiest does {max(cores) / max(1, sum(cores) / len(cores)):.1f} times the average",
                        "try": "more of the work in `each`, or rows of the same size"})
        if view["gpu"]["could_go"] and not view["gpu"]["trips"]:
            out.append({"at": "", "what": "gpu", "stake_ns": 0, "why": f"{view['gpu']['could_go']} times an each could go to the GPU", "try": "run it with --gpu, or put gpu on the memory"})
        for name, used in view["lines_brought"].items():
            if used["brought_bytes"] >= 16 * vm.KB and used["used_bytes"] < used["brought_bytes"] * 0.7:
                other = "field" if used["packing"] == "item" else "item"
                one = {"at": "", "what": "packing", "memory": m.memories[name][2].shown, "stake_ns": 0,
                       "why": f"of what came along from {m.memories[name][2].shown}, packed by {used['packing']}, only {used['used_bytes'] / used['brought_bytes']:.0%} was used",
                       "try": f"--pack {m.memories[name][2].shown} by {other}", "_pack": (name, other)}
                out.append(one)
        if tries:
            self.tried(out, view)
        for one in out:
            one.pop("_pack", None)
        out.sort(key=lambda one: -one["stake_ns"])
        return out

    def tried(self, out, view):
        """Changes of packing need no new compile: try each, and say what it did."""
        for one in out:
            if "_pack" not in one:
                continue
            name, how = one["_pack"]
            pack = dict(self.options["pack"], **{name: how})
            other = Seer(self.program, self.sources, self.calls, self.options["cores"], self.options["gpu"], pack, order=1, touches=1, home=self.options["home"])
            other.run()
            s = other.machine.summary()
            one["tried"] = {"before_ns": view["ns"], "after_ns": s["ns"], "far_before": view["far"], "far_after": s["far"] + s["far_puts"],
                            "same_result": other.result == self.result}
            one["stake_ns"] = max(0, view["ns"] - s["ns"])
            one["tried"]["helped"] = s["ns"] < view["ns"] * 0.98


def text(view):
    out = [f"{view['program']}: about {vm.time_of(view['ns'])} by the guess of a clock, {vm.many(view['steps'])} steps on {len(view['cores'])} cores"]
    out += ["", "functions:"] + [f"  {f['share']:>6.1%}  {f['name']}" for f in view["functions"][:6]]
    out += ["", "lines:"]
    for line in view["lines"][:8]:
        why = ", ".join(f"{k.replace('_', ' ')} {v:.0%}" for k, v in sorted(line["because"].items(), key=lambda p: -p[1]))
        out.append(f"  {line['share']:>6.1%}  {line['at']:<16} {line['code'][:48]:<48}  {why}")
    if view["eaches"]:
        out += ["", "each:"]
        for one in sorted(view["eaches"], key=lambda e: -e["ns"])[:8]:
            needs = one.get("needs_the_one_before_for")
            after = "" if needs is None else f", needs the one before for {', '.join(needs)}" if needs else ", does not need the one before"
            after += f", joined: {one['joined']}" if one.get("joined") else ""
            out.append(f"  {one['at']:<16} over {one['over']:<14} {one['runs']}x {one['rows'] // max(1, one['runs'])} rows, {vm.time_of(one['ns'])}, waited {vm.time_of(one['waited_ns'])}{after}")
    if view["loops"]:
        out += ["", "loops that ran most:"]
        for loop in view["loops"][:6]:
            kind = "each" if loop["each"] else "loop"
            out.append(f"  {loop['share']:>6.1%}  {kind} in {loop['function']} at {', '.join(loop['at'])}: {loop['on_one_core']:.0%} on one core, "
                       + ", ".join(f"{k} {v / loop['steps']:.0%}" for k, v in list(loop["ops"].items())[:5]))
    if view["walks"]:
        out += ["", "how lines walk through memory, in the window:"]
        for w in view["walks"][:8]:
            out.append(f"  {w['at']:<16} {w['memory']:<26} {w['touches']:>8} touches, {w['in_order']:.0%} in order, steps of {w['usual_step_bytes']} bytes")
    runs = view["order"]["runs"]
    if runs:
        out += ["", f"the order, from step {view['order']['from_step']:,}:"]
        for r in runs[:12]:
            rows = f" rows {'-'.join(map(str, r['rows']))}" if r["rows"] else ""
            out.append(f"  core {r['core']}  {r['at']:<16} {r['steps']:>4} steps{rows}  {', '.join(f'{k} {v}' for k, v in r['ops'].items())}")
    out += ["", "rethink:"]
    tried_for_nothing = [one for one in view["rethink"] if one.get("tried") and not one["tried"]["helped"]]
    for k, one in enumerate([one for one in view["rethink"] if one not in tried_for_nothing][:8], 1):
        tried = one.get("tried")
        did = f"  [tried: {vm.time_of(tried['before_ns'])} -> {vm.time_of(tried['after_ns'])}, far {tried['far_before']:,} -> {tried['far_after']:,}" \
              f"{', same answer' if tried['same_result'] else ', ANOTHER ANSWER'}{'' if tried['helped'] else ', so not worth it'}]" if tried else ""
        out.append(f"  {k}. {one['at'] or one['what']}: {one['why']}. Try: {one['try']}{did}")
    if tried_for_nothing:
        out.append("  tried, and not worth it: " + ", ".join(one["try"].removeprefix("--pack ") for one in tried_for_nothing))
    if not view["rethink"]:
        out.append("  nothing stands out")
    return "\n".join(out)


def live(seer, every, out=print, read=sys.stdin):
    """A line of JSON every `every` steps, until it is done or `stop` comes in. True if it was stopped."""
    m = seer.machine
    before = [0] * len(m.of_line)
    while True:
        more = seer.run(every)
        now = [one.steps for one in m.of_line]
        busiest = max(range(len(now)), key=lambda i: now[i] - before[i], default=0)
        out(json.dumps({"steps": m.m.total, "ns": round(in_ns(vm.LIB.vm_time(m.m) - m.from_time)), "at": seer.place(m.steps[m.m.at][5]),
                        "function": seer.shown(m.function_at()), "core": m.m.core, "row": m.m.each_row[m.m.each_turn] if m.m.busy else None,
                        "busiest": seer.place(busiest), "busiest_steps": now[busiest] - before[busiest], "done": not more}))
        sys.stdout.flush()
        before = now
        if not more:
            return False
        if read is not None and not read.isatty():
            try:
                ready, _, _ = select.select([read], [], [], 0)
            except (ValueError, OSError):
                ready = []
            if ready and read.readline().strip() == "stop":
                return True


def main():
    words, o = [], {"cores": 6, "gpu": False, "pack": {}, "from": 0, "order": 400, "json": False, "try": True, "live": 0}
    args = sys.argv[1:]
    while args:
        word = args.pop(0)
        if word in ("--gpu", "--json"):
            o[word[2:]] = True
        elif word == "--no-try":
            o["try"] = False
        elif word in ("--cores", "--from", "--order", "--live"):
            o[word[2:]] = int(args.pop(0))
        elif word == "--pack":
            name, _, how = args.pop(0), args.pop(0), args.pop(0)
            o["pack"][name] = how
        else:
            words.append(word)
    if not words:
        print(__doc__)
        return 1
    try:
        program, sources = load(words[0])
        from pathlib import Path
        home = Path(words[0]) if Path(words[0]).is_dir() else Path(words[0]).parent
        calls = calls_of(words[1:]) or [("start", [])]
        pack = {}
        for name, how in o["pack"].items():
            found = [m.name for m in program.memories.values() if m.shown == name or m.name == name]
            if not found:
                raise Wrong(f"there is no memory called {name}")
            pack[found[0]] = how
        seer = Seer(program, sources, calls, o["cores"], o["gpu"], pack, o["from"], o["order"], home=home)
        if o["live"]:
            if live(seer, o["live"]):
                return 0
        else:
            seer.run()
        view = seer.view()
        view["rethink"] = seer.rethink(view, o["try"])
        print(json.dumps(view, indent=1) if o["json"] else text(view))
    except (Wrong, CompileError, ValueError, OSError) as error:
        print(error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
