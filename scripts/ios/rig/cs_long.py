#!/usr/bin/env python3
"""Counter-Strike long session for the iOS rig: one process, changelevel
through every map for many laps with the game's bots, memory sampled at the
same point on every map (RSS and the engine's pools), bots kicked and added
again each lap. Growth shows as lap-to-lap drift at the same map and point.

usage (as the rig user, under xvfb-run):
  cs_long.py W OUT [--maps ...] [--laps 20] [--dwell 15] [--bots 10]

OUT/memory.tsv as drive.py's (lap, map, point, RSS MB, pools MB, seconds);
OUT/drift.tsv at the end: per map, the RSS and pools of lap 2, lap 3 and the
last lap, and the last minus lap 2. Maps need their .nav already (run
cs_tour.py once), or lap 1 builds them.
"""
import argparse, collections, glob, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import Rig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("out")
    ap.add_argument("--maps", default="")
    ap.add_argument("--laps", type=int, default=20)
    ap.add_argument("--dwell", type=float, default=15)
    ap.add_argument("--bots", type=int, default=10)
    a = ap.parse_args()
    maps = a.maps.split(",") if a.maps else sorted(os.path.basename(m)[:-4] for m in glob.glob(os.path.join(a.root, "cstrike/maps/*.bsp")))

    rig = Rig(a.root, a.out, "cstrike", extra=["+maxplayers", "16"])
    rig.pump(8); rig.wait_mark(180)
    for c in ["mp_freezetime 2", "mp_roundtime 1", "bot_join_after_player 0", "mp_timelimit 0",
              "mp_maxrounds 0", "mp_winlimit 0", "mp_chattime 0", "mp_autokick 0"]:
        rig.send(c)
    rig.sample(0, "-", "menu")
    rig.send("map " + maps[0]); rig.wait_mark(600); rig.pump(3)
    rig.send("jointeam 6")
    rig.sample(0, maps[0], "first")
    for lap in range(1, a.laps + 1):
        rig.send("bot_kick"); rig.send("bot_quota %d" % a.bots); rig.wait_mark()
        for m in maps:
            rig.send("changelevel " + m)
            if not rig.wait_mark(600):
                rig.event("lap %d: %s did not load" % (lap, m)); rig.quit(); return
            rig.pump(a.dwell)
            rig.sample(lap, m, "played")
            if rig.p.poll() is not None:
                rig.event("game exited at lap %d %s" % (lap, m)); return
        rig.sample(lap, "-", "lapend")
    rc = rig.quit()
    rig.event("exit code %s" % rc)

    rows = [l.split("\t") for l in open(os.path.join(a.out, "memory.tsv"))]
    by = collections.defaultdict(dict)
    for r in rows:
        if len(r) >= 5 and r[2] == "played":
            by[r[1]][int(r[0])] = (float(r[3]), float(r[4]))
    with open(os.path.join(a.out, "drift.tsv"), "w") as f:
        f.write("map\trss2\trss3\trssN\tdRSS(N-2)\tpools2\tpools3\tpoolsN\tdPools(N-2)\n")
        for m in maps:
            d = by.get(m, {})
            if 2 in d and d:
                n = max(d)
                f.write("%s\t%.1f\t%.1f\t%.1f\t%+.1f\t%.2f\t%.2f\t%.2f\t%+.2f\n" % (m, d[2][0], d.get(3, (0, 0))[0], d[n][0], d[n][0] - d[2][0],
                        d[2][1], d.get(3, (0, 0))[1], d[n][1], d[n][1] - d[2][1]))


if __name__ == "__main__":
    main()
