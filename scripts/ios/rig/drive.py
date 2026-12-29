#!/usr/bin/env python3
"""Xash3D iOS rig driver: runs the Linux build (the phone's gles3compat
renderer, under Xvfb) and feeds console commands through stdin (the rig's
stdin patch, XASH_RIG_STDIN=1). Tours levels: map, cheats, saves, loads,
and samples memory at the same points every lap so growth shows.

usage (as the rig user, under xvfb-run):
  drive.py W OUT [--game valve] [--maps c1a0,c1a1] [--laps 3] [--saveloops 1]
           [--dwell 5] [--cmd "..."]...

W is the rig's game root (build.sh's w-asan or w-plain); OUT gets
console.log (everything), events.log (errors, warnings, timeouts) and
memory.tsv: lap, map, point, RSS MB, engine pools MB, seconds.

The structure (pump / send / wait_mark / sample) is the reusable part:
play-through and leak scripts import it (from drive import Rig).
"""
import argparse, atexit, os, re, select, signal, subprocess, sys, time

# Half-Life's maps in play order (from each map's trigger_changelevel; side
# maps you enter and leave again, like c1a1d or c1a4f, sit after the map
# they hang off); OF and BS likewise. Others: --maps, or --chain hazard
# (the Hazard Course; t0a0b is an older copy no map leads to), ofboot
# (OF's boot camp) or bshazard (BS's hazard course).
CHAIN = {
    "valve": ("c0a0 c0a0a c0a0b c0a0c c0a0d c0a0e c1a0 c1a0d c1a0a c1a0b c1a0e c1a0c c1a1 c1a1a c1a1f c1a1b "
              "c1a1c c1a1d c1a2 c1a2d c1a2a c1a2b c1a2c c1a3 c1a3d c1a3a c1a3b c1a3c c1a4 c1a4k c1a4b c1a4f "
              "c1a4d c1a4e c1a4i c1a4g c1a4j c2a1 c2a1b c2a1a c2a2 c2a2a c2a2b1 c2a2b2 c2a2c c2a2d c2a2e "
              "c2a2f c2a2g c2a2h c2a3 c2a3a c2a3b c2a3c c2a3d c2a3e c2a4 c2a4a c2a4b c2a4c c2a4d c2a4e c2a4f "
              "c2a4g c2a5 c2a5w c2a5x c2a5a c2a5b c2a5c c2a5d c2a5e c2a5f c2a5g c3a1 c3a1a c3a1b c3a2e "
              "c3a2 c3a2a c3a2b c3a2c c3a2f c3a2d c4a1 c4a2 c4a2a c4a2b c4a1a c4a1b c4a1c c4a1d c4a1e c4a1f "
              "c4a3 c5a1").split(),
    "gearbox": ("of0a0 of1a1 of1a2 of1a3 of1a4 of1a4b of1a5 of1a5b of1a6 of2a1 of2a1b of2a2 of2a3 of2a4 of2a5 "
                "of2a6 of3a1 of3a1b of3a2 of3a4 of3a5 of3a6 of4a1 of4a2 of4a3 of4a4 of4a5 of5a1 of5a2 of5a3 of5a4 "
                "of6a1 of6a2 of6a3 of6a4 of6a4b of6a5 of7a0").split(),
    "bshift": ("ba_tram1 ba_tram2 ba_tram3 ba_security1 ba_security2 ba_maint ba_elevator ba_canal1 "
               "ba_canal1b ba_canal2 ba_canal3 ba_yard1 ba_yard2 ba_yard3a ba_yard3b ba_yard3 ba_yard4 "
               "ba_yard4a ba_yard5 ba_yard5a ba_teleport1 ba_xen1 ba_xen2 ba_xen3 ba_xen4 ba_xen5 "
               "ba_xen6 ba_power1 ba_power2 ba_teleport2 ba_outro").split(),
    "hazard": "t0a0 t0a0a t0a0b1 t0a0b2 t0a0c t0a0d".split(),
    "ofboot": "ofboot0 ofboot1 ofboot2 ofboot3 ofboot4".split(),
    "bshazard": "ba_hazard1 ba_hazard2 ba_hazard3 ba_hazard4 ba_hazard5 ba_hazard6".split(),
}

ALERT = re.compile(r"Error|ERROR|Host_Error|Sys_Error|Segmentation|AddressSanitizer|LeakSanitizer|"
                   r"runtime error|overflow|can't find|Couldn't open|not found|missing|FATAL|Assert|Crash:")
# the engine's crash handler prints this, then (on Linux) waits in an SDL
# message box that never returns under Xvfb: treat it as the game's end
CRASH = re.compile(r"Crash: signal")


class Rig:
    def __init__(self, root, out, game="valve", extra=(), log_name="console.log"):
        self.root, self.out, self.game = root, out, game
        os.makedirs(out, exist_ok=True)
        self.log = open(os.path.join(out, log_name), "a", errors="replace")
        self.events = open(os.path.join(out, "events.log"), "a")
        self.mem = open(os.path.join(out, "memory.tsv"), "a")
        self.lines, self.buf, self.nmark, self.t0 = [], b"", 0, time.time()
        args = ["stdbuf", "-oL", "-eL", "./xash3d", "-game", game, "-dev", "1", "-windowed",
                "-width", "852", "-height", "393", "-ref", "gles3compat", "-nointro",
                "+set", "ios_cheat_ammo", "0", "+sv_cheats", "1", "+developer", "1"] + list(extra)
        # the phone's GLES 3.0 (ANGLE on Metal) has no glBufferStorage, so its
        # shim runs ASYNC MAP: do the same unless RIG_BUFSTOR=1 (Mesa's path)
        if os.environ.get("RIG_BUFSTOR") != "1":
            args.insert(args.index("-nointro"), "-nobufstor")
        env = dict(os.environ, XASH_RIG_STDIN="1", SDL_AUDIODRIVER="dummy", LD_LIBRARY_PATH=root,
                   ASAN_OPTIONS=os.environ.get("ASAN_OPTIONS",
                       "verify_asan_link_order=0:detect_leaks=1:halt_on_error=0:log_path=" + os.path.join(out, "asan")))
        self.p = subprocess.Popen(args, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, env=env, bufsize=0,
                                  start_new_session=True)
        self.crashed = False
        # never leave the game running behind us (it shares the game root's save/)
        atexit.register(self.kill)
        # timeout(1) and kill send SIGTERM: exit through atexit, killing the game
        for sig in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, lambda *_, n=sig: sys.exit(128 + n))

    def kill(self):
        """Kills the game's whole process group (stdbuf, xash3d, children)."""
        if self.p.poll() is None:
            try:
                os.killpg(self.p.pid, signal.SIGKILL)
            except OSError:
                pass
            self.p.wait()

    def event(self, s):
        self.events.write("%7.1f %s\n" % (time.time() - self.t0, s)); self.events.flush()

    def pump(self, t):
        end = time.time() + t
        while (left := end - time.time()) > 0:
            r, _, _ = select.select([self.p.stdout], [], [], min(left, 0.2))
            if self.crashed:
                # let the handler print its stack trace, then end it
                self.pump_rest(2)
                self.kill()
                return False
            if not r:
                if self.p.poll() is not None:
                    return False
                continue
            d = os.read(self.p.stdout.fileno(), 65536)
            if not d:
                return False
            self.buf += d
            while b"\n" in self.buf:
                ln, self.buf = self.buf.split(b"\n", 1)
                s = ln.decode("utf-8", "replace")
                self.log.write(s + "\n")
                self.lines.append(s)
                if ALERT.search(s) and "RIGMARK" not in s:
                    self.event(s)
                if CRASH.search(s) and not self.crashed:
                    self.crashed = True
                    self.event("CRASH: game crashed (above); stack in console.log; killing it")
        self.log.flush()
        return True

    def pump_rest(self, t):
        end = time.time() + t
        while time.time() < end and select.select([self.p.stdout], [], [], 0.2)[0]:
            d = os.read(self.p.stdout.fileno(), 65536)
            if not d:
                break
            self.log.write(d.decode("utf-8", "replace"))
        self.log.flush()

    def send(self, cmd):
        try:
            self.p.stdin.write((cmd + "\n").encode()); self.p.stdin.flush()
        except (BrokenPipeError, OSError):
            pass

    def cheats(self, cmds=("god", "notarget"), timeout=60):
        """Turns toggles like god on once the client is in the game: sent
        before it has connected they are lost ("Unknown command")."""
        for c in cmds:
            end = time.time() + timeout
            while time.time() < end and not self.crashed:
                out = self.output_since(c, 30)
                if any(re.search(r"\b%s ON" % ("godmode" if c == "god" else c), x) for x in out):
                    break
                if any(re.search(r"\b%s OFF" % ("godmode" if c == "god" else c), x) for x in out):
                    continue  # was on already: toggle back
                self.pump(1)
            else:
                if not self.crashed:
                    self.event("%s: never turned on" % c)

    def wait_mark(self, timeout=120):
        """Sends an echo and waits for it: everything sent before has run."""
        self.nmark += 1
        mark = "RIGMARK_%d" % self.nmark
        start = len(self.lines)
        self.send("echo " + mark)
        end = time.time() + timeout
        while time.time() < end:
            if not self.pump(0.3):
                self.event("game exited waiting for " + mark)
                return False
            if any(mark in s for s in self.lines[start:]):
                return True
        self.event("timeout waiting for " + mark)
        return False

    def output_since(self, cmd, timeout=60):
        """Runs a command and returns what it printed."""
        start = len(self.lines)
        self.send(cmd)
        self.wait_mark(timeout)
        return self.lines[start:]

    def rss_mb(self):
        # the engine's own process (stdbuf execs it, so it is self.p)
        try:
            for ln in open("/proc/%d/status" % self.p.pid):
                if ln.startswith("VmRSS:"):
                    return int(ln.split()[1]) / 1024.0
        except OSError:
            pass
        return -1

    def pools_mb(self):
        # memlist ends with the engine's total of its own pools
        out = self.output_since("memlist")
        tot = -1
        for s in out:
            m = re.search(r"([\d.]+)\s*(MB|KB|bytes).*total", s, re.I) or re.search(r"total.*?([\d.]+)\s*(MB|KB|bytes)", s, re.I)
            if m:
                v = float(m.group(1)); u = m.group(2).upper()
                tot = v if u == "MB" else v / 1024 if u == "KB" else v / 1048576
        return tot

    def sample(self, lap, level, point):
        self.mem.write("%d\t%s\t%s\t%.1f\t%.2f\t%.0f\n" % (lap, level, point, self.rss_mb(), self.pools_mb(), time.time() - self.t0))
        self.mem.flush()

    def quit(self, timeout=60):
        try:
            self.send("quit")
        except BrokenPipeError:
            pass
        end = time.time() + timeout
        while self.p.poll() is None and time.time() < end:
            self.pump(0.5)
        if self.p.poll() is None:
            self.event("did not quit: killed")
            self.kill()
        return self.p.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("out")
    ap.add_argument("--game", default="valve")
    ap.add_argument("--maps", default="")
    ap.add_argument("--chain", default="", help="a CHAIN other than the game's own (hazard)")
    ap.add_argument("--laps", type=int, default=1)
    ap.add_argument("--saveloops", type=int, default=1)
    ap.add_argument("--dwell", type=float, default=5, help="seconds of play in each map before saving")
    ap.add_argument("--cmd", action="append", default=[], help="extra console command at start")
    a = ap.parse_args()
    maps = a.maps.split(",") if a.maps else CHAIN[a.chain or a.game]

    rig = Rig(a.root, a.out, a.game)
    rig.pump(8)
    rig.wait_mark(180)
    for c in a.cmd:
        rig.send(c)
    rig.sample(0, "-", "menu")
    for lap in range(1, a.laps + 1):
        for m in maps:
            rig.send("map " + m)
            if not rig.wait_mark(300):
                break
            rig.cheats()
            rig.pump(a.dwell)
            rig.sample(lap, m, "loaded")
            for i in range(a.saveloops):
                rig.send("save rig"); rig.wait_mark()
                rig.send("load rig"); rig.wait_mark(300)
                rig.pump(1)
                rig.sample(lap, m, "load%d" % (i + 1))
        rig.sample(lap, "-", "lapend")
        if rig.crashed:
            break
    rc = rig.quit()
    rig.event("exit code %s" % rc)
    sys.exit(3 if rig.crashed else 0)


if __name__ == "__main__":
    main()
