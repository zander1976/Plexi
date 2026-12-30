"""Play a game while you change it. play.py starts this.

The window is one program that stays open. Every version of the game is a library that it loads. When a file
changes, two versions are built at the same time: a quick one that takes over right away, and a good one that
takes over when it is ready. Both give exactly the same answers, the good one is only faster.

All memory moves along to the next version, by name. Things of start() are not done again: press R for that.
"""
import fcntl
import os
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from choices import Choices
from compiler import CompileError
from play import FLAGS, HERE, home, on_gpu, write_c

LOOK_EVERY = 0.02       # seconds
OPEN_ENDS = ["-undefined", "dynamic_lookup"] * (sys.platform == "darwin")    # what is outside is in the window
PATIENCE = 3            # seconds without an answer, and then the game must be stuck


class Live:
    def __init__(self, path, say=print):
        self.path, self.say = path, say
        self.folder = HERE / "build" / "live" / path.stem
        self.memory = self.folder / "memory"
        self.window = None
        self.parts, self.looks = None, None     # what the newest version needs around it, and what the open window has
        self.answers, self.start_again = queue.Queue(), threading.Event()
        self.text = self.maybe = None       # what is being used, and what we saw a moment ago
        self.version = 0
        self.builds = []                    # (kind, process, library), of the newest version only
        self.library = None                 # what the window runs now
        self.changed_at, self.what, self.times = 0, "", []

    def run(self):
        self.folder.parent.mkdir(parents=True, exist_ok=True)
        with open(self.folder.with_name(f"{self.path.stem}.lock"), "w") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:                 # somebody plays this already, and two would throw away each other's files
                self.folder = self.folder.with_name(f"{self.path.stem}-{os.getpid()}")
                self.memory = self.folder / "memory"
            return self.play()

    def play(self):
        shutil.rmtree(self.folder, ignore_errors=True)
        self.folder.mkdir(parents=True)
        self.say(f"Change {self.path.name} while you play. R starts over, escape stops.")
        try:
            while self.look():
                time.sleep(LOOK_EVERY)
        except KeyboardInterrupt:
            pass
        finally:
            self.stop_builds()
            if self.window and self.window.poll() is None:
                self.window.kill()
            if self.folder.name != self.path.stem:
                shutil.rmtree(self.folder, ignore_errors=True)
        return 0

    def look(self):
        """One look at everything. False when the player closed the window."""
        if self.window and self.window.poll() is not None:
            if self.window.returncode == 0:
                return False
            self.lost("The game stopped.")
        self.look_at_files()
        self.look_at_builds()
        if self.start_again.is_set():
            self.start_again.clear()
            if self.window and self.library:
                fresh = self.library.with_name(f"again{time.monotonic_ns()}{self.library.suffix}")
                shutil.copy2(self.library, fresh)       # the same file would still have its old memory
                self.ask(f"start with {fresh}")
                fresh.unlink()
        return True

    # Files

    def look_at_files(self):
        try:
            chosen = Choices.read(home(self.path))
            text = chosen.files(self.path)
        except (OSError, UnicodeDecodeError, CompileError):
            return                          # someone is just writing it
        seen_twice, self.maybe = text == self.maybe, text
        if text == self.text or not seen_twice:
            return
        before, self.text = self.text or {}, text
        changed = [f"{name}.plexi" for name in sorted({*before, *text}) if before.get(name) != text.get(name)]
        self.what = ", ".join(changed) if before else self.path.name
        self.changed_at, self.times = time.monotonic(), []
        self.stop_builds()
        self.version += 1
        folder = self.folder / str(self.version)
        try:
            self.parts = write_c(text, self.path.stem, folder, is_live=True, at=home(self.path), change=chosen.change)
        except CompileError as error:
            words = f"{error.file or 'main'}.plexi, line {error.line}: {error.message}"
            self.say(words)
            if self.window:
                self.ask(f"wrong {words}")
            return
        for kind, how in (("running", "-O0"), ("full speed", "-O2")):
            library = folder / f"{how[1:]}.so"
            self.builds.append((kind, subprocess.Popen(["cc", *self.parts.game, *on_gpu(folder / f"{self.path.stem}.c"), "-w", *chosen.flags(), how, "-shared", "-fPIC", *OPEN_ENDS, "-o",
                                                         str(library)],
                                                        start_new_session=True),
                                library))

    def stop_builds(self):
        """Also what the C compiler started itself, or that would still write in a folder that is gone."""
        for _, process, _ in self.builds:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except OSError:
                pass                        # it was done already
            process.wait()
        self.builds = []

    # Versions

    def look_at_builds(self):
        done = [b for b in self.builds if b[1].poll() is not None]
        if not done:
            return
        self.builds = [b for b in self.builds if b not in done]
        kind, process, library = done[-1]                       # the best one
        if process.returncode:
            self.say("The C compiler does not like this. That is a mistake in plexi, not in your game.")
            return
        self.use(library)
        if not self.builds or kind == "full speed":
            self.stop_builds()
        self.times.append(f"{kind} after {time.monotonic() - self.changed_at:.2f} s")
        if not self.builds:
            self.say(f"{self.what}: {', '.join(self.times)}")
            for old in self.folder.iterdir():
                if old.is_dir() and old.name != str(self.version):
                    shutil.rmtree(old, ignore_errors=True)

    def use(self, library):
        if self.window and self.looks != self.parts.looks:      # the C code around the game is different now
            if self.ask("keep"):
                self.window.stdin.close()
                self.window.wait()
            self.window = None
        if self.window is None:
            self.open_window()
        if not self.ask(f"go on with {library}"):               # stuck: go on in a new window
            self.open_window()
            self.ask(f"go on with {library}")
        self.library = library

    def open_window(self):
        self.answers = queue.Queue()
        if self.looks != self.parts.looks:
            subprocess.run(["cc", *FLAGS, "-O2", "-DGAME_IS_LIVE", *self.parts.host, *self.parts.host_flags, "-o",
                            str(self.folder / "window"), *self.parts.libraries,
                            *["-ldl", "-rdynamic"] * (sys.platform == "linux")], check=True)
            self.looks = self.parts.looks
        self.window = subprocess.Popen([self.folder / "window", "live", self.memory], cwd=home(self.path), text=True,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        threading.Thread(target=self.hear, args=(self.window, self.answers), daemon=True).start()

    def hear(self, window, answers):
        for line in window.stdout:
            if line.strip() == "again":
                self.start_again.set()
            else:
                answers.put(line.strip())
        window.stdout.close()

    def ask(self, words):
        """Tell the window something. False if it did not do it, and then there is no window any more."""
        try:
            self.window.stdin.write(words + "\n")
            self.window.stdin.flush()
            answer = self.answers.get(timeout=PATIENCE)
        except (OSError, ValueError, queue.Empty):
            answer = None
        if answer != "yes":
            stuck = self.window.poll() is None
            self.window.kill()
            self.window.wait()
            self.lost("The game was stuck." if stuck else "The game stopped.")
            return False
        return True

    def lost(self, words):
        try:
            self.window.stdin.close()
        except OSError:
            pass                            # it still had something to hear, but nobody is there
        self.window = None
        self.say(f"{words} Change something and save, and it goes on from just before that.")
