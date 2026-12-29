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
        n = sum(1 for s in self.h.lines if "entered the game" in s)
        for i in range(120):
            self.h.pump(0.5)
            if sum(1 for s in self.h.lines if "entered the game" in s) > n:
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


if __name__ == "__main__":
    root, out, game, hostargs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split()
    if game == "ag":
        mp.write_ag_modes(os.path.join(root, "ag"))
    Both(root, out, game, hostargs).run(sys.argv[5:])
