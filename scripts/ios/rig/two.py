#!/usr/bin/env python3
"""Two players on the rig: a listen server (the host, as the app starts it)
and a second client process that connects to it. Commands run on the host's
console; "c2 <cmd>" runs one on the client's; "client" starts the client and
waits for it to enter; "sleep N" plays N seconds.

  two.py W OUT GAME "HOST ARGS" cmd...      (as the rig user under xvfb-run)

For GAME ag the launcher's mode configs are written first (mp.py).
The rig's AG/co-op builds have "rig_frag N [world]" and "rig_inv N"
(scripts/ios/rig/build.sh), client commands for kills and inventories.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import Rig
import mp


class Both:
    def __init__(self, root, out, game, hostargs):
        self.root, self.out, self.game, self.c = root, out, game, None
        self.port = "27040"
        if "-port" in hostargs:
            self.port = hostargs[hostargs.index("-port") + 1]
        self.h = Rig(root, out, game, extra=hostargs)
        orig = self.h.pump
        def pump(t):
            # both drain their output, so neither blocks on a full pipe
            end = time.time() + t
            ok = True
            while ok and time.time() < end:
                ok = orig(min(0.25, max(0.01, end - time.time())))
                if self.c and self.c.p.poll() is None:
                    self.c.pump(0.01)
            return ok
        self.h.pump = pump

    def client(self, extra=()):
        self.c = Rig(self.root, os.path.join(self.out, "c2"), self.game,
                     extra=list(extra) + ["+connect", "127.0.0.1:" + self.port])
        # in: the host's status lists a second player (co-op logs nothing)
        for i in range(30):
            self.h.pump(2)
            if any(" 127.0.0.1:" in s and s.lstrip("\x1b[0m").find("#") >= 0
                   for s in self.h.output_since("status")):
                self.h.pump(2)
                return True
        self.h.event("client did not enter")
        return False

    def run(self, cmds):
        h = self.h
        h.pump(8); h.wait_mark(180)
        for cmd in cmds:
            if h.p.poll() is not None:
                h.event("host died"); break
            if cmd.startswith("sleep "):
                h.pump(float(cmd[6:]))
            elif cmd == "client":
                self.client()
            elif cmd.startswith("c2 "):
                if self.c:
                    self.c.send(cmd[3:]); h.pump(0.5)
            else:
                h.send(cmd); h.wait_mark(120)
        if self.c:
            self.c.event("exit %s" % self.c.quit())
        h.event("exit %s" % h.quit())


def _main():
    root, out, game, hostargs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split()
    if game in ("coopwalk", "coopall"):
        from drive import CHAIN
        maps = CHAIN["valve"]
        if len(sys.argv) > 5 and sys.argv[5]:
            a, z = sys.argv[5].split(":")
            maps = maps[maps.index(a):maps.index(z) + 1]
        return coop_walk(root, out, maps, hostargs, every=(game == "coopall"))
    if game == "ag":
        mp.write_ag_modes(os.path.join(root, "ag"))
    Both(root, out, game, hostargs).run(sys.argv[5:])


def coop_walk(root, out, maps, hostargs, start_client=True, every=False):
    """Co-op through the campaign: from each map, the trigger_changelevel
    that leads to the next one (rig_changelevel N, as if the host walked
    in), then checks both players came along, alive and together."""
    import math, re
    b = Both(root, out, "valve", hostargs)
    h = b.h
    h.pump(8); h.wait_mark(180)
    summary = open(os.path.join(out, "coop.tsv"), "a")
    def row(*f):
        summary.write("\t".join(str(x) for x in f) + "\n"); summary.flush()
    def landed(start, timeout=60):
        end = time.time() + timeout
        while time.time() < end:
            h.pump(0.5)
            for s in h.lines[start:]:
                m = re.search(r"Spawn Server: (\S+)", s)
                if m:
                    h.pump(4); h.wait_mark(120)
                    return m.group(1)
                if "rig_changelevel: none" in s:
                    return None
            if h.p.poll() is not None:
                return "DIED"
        return "TIMEOUT"
    def players():
        inv = {}
        for i in (1, 2):
            for s in h.output_since("rig_inv %d" % i):
                m = re.search(r"rig_inv %d: alive (\d) health (-?\d+).*origin (\S+) (\S+) (\S+):" % i, s)
                if m:
                    inv[i] = (int(m.group(1)), int(m.group(2)), tuple(float(m.group(k)) for k in (3, 4, 5)))
        return inv
    h.send("map " + maps[0]); landed(len(h.lines) - 1, 120)
    if start_client:
        b.client()
    if every:
        # every trigger_changelevel of every map
        for cur in maps:
            for n in range(16):
                start = len(h.lines); h.send("map " + cur)
                if landed(start, 120) != cur:
                    row(cur, n, "MAP_FAILED"); break
                h.pump(5)
                h.sample(1, cur, "t%d" % n)
                start = len(h.lines)
                h.send("rig_changelevel %d" % n)
                got = landed(start)
                if got is None:
                    break
                if got in ("DIED", "TIMEOUT"):
                    row(cur, n, got); 
                    if got == "DIED": return
                    continue
                inv = players()
                d = math.dist(inv[1][2], inv[2][2]) if 1 in inv and 2 in inv else -1
                ok = len(inv) == 2 and inv[1][0] and inv[2][0] and 16 <= d < 512
                row(cur, n, "ok" if ok else "PLAYERS", got,
                    "p1=%s p2=%s dist=%.0f" % (inv[1][:2] if 1 in inv else "-", inv[2][:2] if 2 in inv else "-", d))
        if b.c:
            b.c.event("exit %s" % b.c.quit())
        h.event("exit %s" % h.quit())
        return
    for cur, nxt in zip(maps, maps[1:]):
        h.sample(1, cur, "before")
        got, tried = None, []
        for n in range(12):
            start = len(h.lines)
            h.send("rig_changelevel %d" % n)
            got = landed(start)
            tried.append(str(got))
            if got in (None, "DIED", "TIMEOUT") or got == nxt:
                break
            # it led elsewhere (back, or a side map): return and try the next
            start = len(h.lines); h.send("map " + cur); landed(start, 120); h.pump(6)
        if got == "DIED":
            row(cur, nxt, "DIED", ",".join(tried)); break
        if got != nxt:
            row(cur, nxt, "NO_TRIGGER", ",".join(tried))
            start = len(h.lines); h.send("map " + nxt); landed(start, 120); h.pump(6)
            continue
        inv = players()
        d = -1
        if 1 in inv and 2 in inv:
            d = math.dist(inv[1][2], inv[2][2])
        ok = len(inv) == 2 and inv[1][0] and inv[2][0] and 0 <= d < 512
        row(cur, nxt, "ok" if ok else "PLAYERS", "trigger=%d" % (len(tried) - 1),
            "p1=%s p2=%s dist=%.0f" % (inv.get(1, "-")[:2] if 1 in inv else "-", inv.get(2, "-")[:2] if 2 in inv else "-", d))
        h.sample(1, nxt, "arrived")
    if b.c:
        b.c.event("exit %s" % b.c.quit())
    h.event("exit %s" % h.quit())


if __name__ == "__main__":
    _main()
