#!/usr/bin/env python3
"""Counter-Strike tour for the iOS rig: every map on a listen server with
the game's own bots, rounds counted from the server log (sv_logecho).

usage (as the rig user, under xvfb-run):
  cs_tour.py W OUT [--maps de_dust2,cs_office] [--laps 1] [--dwell 150]
             [--bots 10] [--join spec|ct|t] [--cmd "..."]...

Per map: map, the player joins (spectator by default, so bots play both
sides), bot_quota, DWELL seconds of play, memory sampled at "loaded" and
"played". OUT/rounds.tsv: lap, map, then counts of each log event (rounds
started and ended, wins by side, bomb planted / defused / exploded,
hostages touched / rescued, VIP, kills, radio, chat), nav built or not.
Maps default to every maps/*.bsp of W/cstrike.
"""
import argparse, glob, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import Rig

EVENTS = [
    ("rstart", r'World triggered "Round_Start"'), ("rend", r'World triggered "Round_End"'),
    ("restart", r'World triggered "Restart_Round_'), ("draw", r'Team "?\w*"? triggered "Round_Draw"|triggered "Round_Draw"'),
    ("t_win", r'Team "TERRORIST" triggered "(Terrorists_Win|Target_Bombed|Hostages_Not_Rescued|VIP_Assassinated|VIP_Not_Escaped)"'),
    ("ct_win", r'Team "CT" triggered "(CTs_Win|Bomb_Defused|Target_Saved|All_Hostages_Rescued|VIP_Escaped)"'),
    ("planted", r'triggered "Planted_The_Bomb"'), ("defused", r'triggered "Defused_The_Bomb"'),
    ("bombed", r'triggered "Target_Bombed"'), ("bomb_got", r'triggered "(Got_The_Bomb|Spawned_With_The_Bomb)"'),
    ("h_touch", r'triggered "Touched_A_Hostage"'), ("h_rescue", r'triggered "Rescued_A_Hostage"'),
    ("h_killed", r'triggered "Killed_A_Hostage"'),
    ("vip", r'triggered "(Became_VIP|Escaped_As_VIP|Assassinated_The_VIP)"'),
    ("kills", r'" killed "'), ("suicide", r'committed suicide'), ("teamkill", r'triggered "Killed_Teammate"|teamkilled'),
    ("radio", r'\(RADIO\)|\(Radio\)'), ("say", r'" say(_team)? "'),
    ("stuck", r'stuck|Stuck'), ("nav_saved", r"Navigation file '.*' saved"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("out")
    ap.add_argument("--maps", default="")
    ap.add_argument("--laps", type=int, default=1)
    ap.add_argument("--dwell", type=float, default=150)
    ap.add_argument("--bots", type=int, default=10)
    ap.add_argument("--navwait", type=float, default=900, help="longest wait for a map's nav mesh to build")
    ap.add_argument("--join", default="spec")
    ap.add_argument("--cmd", action="append", default=[])
    a = ap.parse_args()
    maps = a.maps.split(",") if a.maps else sorted(os.path.basename(m)[:-4] for m in glob.glob(os.path.join(a.root, "cstrike/maps/*.bsp")))

    rig = Rig(a.root, a.out, "cstrike", extra=["+maxplayers", "16"])
    rig.pump(8); rig.wait_mark(180)
    for c in ["sv_logecho 1", "log on", "mp_freezetime 3", "mp_roundtime 1.5", "mp_buytime 0.5",
              "bot_join_after_player 0", "bot_auto_vacate 1", "mp_autokick 0", "mp_autoteambalance 1", "mp_timelimit 0",
              "mp_maxrounds 0", "mp_winlimit 0", "hud_takesshots 0"] + a.cmd:
        rig.send(c)
    rig.wait_mark()
    rig.sample(0, "-", "menu")
    tsv = open(os.path.join(a.out, "rounds.tsv"), "a")
    tsv.write("lap\tmap\t" + "\t".join(k for k, _ in EVENTS) + "\tloadsec\n"); tsv.flush()
    for lap in range(1, a.laps + 1):
        for m in maps:
            start = len(rig.lines); t = time.time()
            rig.send("map " + m)
            if not rig.wait_mark(600):
                rig.event("map %s did not load" % m); break
            loadsec = time.time() - t
            rig.pump(3)
            rig.sample(lap, m, "loaded")
            if a.join == "spec":
                rig.send("jointeam 6")
            else:
                rig.send("jointeam %d" % (2 if a.join == "ct" else 1)); rig.send("joinclass 5")
            navstart = len(rig.lines)
            rig.send("bot_quota %d" % a.bots)
            # a map without a .nav builds it at the first bot: wait for it
            # (minutes on a big map) before the timed play
            rig.pump(5)
            if any("Failed to load 'maps/%s.nav'" % m in s for s in rig.lines[start:]):
                end = time.time() + a.navwait
                while time.time() < end and not any("Navigation file" in s and "saved" in s for s in rig.lines[navstart:]):
                    if not rig.pump(2):
                        break
                rig.event("%s: nav built in %.0f s" % (m, a.navwait - (end - time.time())))
                rig.sample(lap, m, "nav")
            rig.pump(a.dwell)
            rig.send("status"); rig.wait_mark()
            rig.sample(lap, m, "played")
            text = rig.lines[start:]
            row = [str(sum(1 for s in text if re.search(rx, s))) for _, rx in EVENTS]
            tsv.write("%d\t%s\t%s\t%.0f\n" % (lap, m, "\t".join(row), loadsec)); tsv.flush()
            rig.send("bot_quota 0"); rig.send("bot_kick"); rig.wait_mark()
        rig.sample(lap, "-", "lapend")
    rc = rig.quit()
    rig.event("exit code %s" % rc)


if __name__ == "__main__":
    main()
