#!/usr/bin/env python3
"""Multiplayer tours for the rig: Counter-Strike with bots, Multiplayer
Modes (AG's modes as the iOS launcher writes them) and Half-Life co-op.
Uses drive.py's Rig (run as the rig user under xvfb-run, like drive.py).

  mp.py W OUT cs   [--maps a,b] [--laps 1] [--rounds 2] [--bots 10]
  mp.py W OUT ag   [--maps a,b] [--modes ffa,gungame,...] [--dwell 40]
  mp.py W OUT coop [--maps c1a0,...] [--dwell 20]

Per map (and mode): loads it, plays (bots, or the co-op walk), counts the
server log's events and samples memory at the same points each lap:
summary.tsv gets one line per map: lap, game, map, mode, result, counts.
"""
import argparse, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import Rig

LAUNCHER = os.environ.get("MP_LAUNCHER") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
                        "engine", "platform", "ios", "launcher_menu.m")

CS_MAPS = ("as_oilrig cs_747 cs_assault cs_backalley cs_estate cs_havana cs_italy cs_militia cs_office "
           "cs_siege de_airstrip de_aztec de_cbble de_chateau de_dust de_dust2 de_inferno de_nuke "
           "de_piranesi de_prodigy de_storm de_survivor de_torn de_train de_vertigo").split()

# co-op: every chapter's start map of launcher_menu.m's coop_chapters
COOP_MAPS = "c0a0 c1a0 c1a1 c1a2 c1a3 c1a4 c2a1 c2a2 c2a3 c2a4 c2a4d c2a5 c3a1 c3a2 c4a1 c4a2 c4a1a c4a3".split()

CS_EVENTS = {
    "round_start": r'World triggered "Round_Start"',
    "round_end": r'World triggered "Round_End"',
    "kills": r'" killed "',
    "planted": r'"Planted_The_Bomb"',
    "defused": r'"Defused_The_Bomb"',
    "bombed": r'"Target_Bombed"',
    "rescued": r'"Rescued_A_Hostage"',
    "hostage_touch": r'"Touched_A_Hostage"',
    "vip_escaped": r'"Escaped_As_VIP"|"VIP_Escaped"',
    "vip_killed": r'"Assassinated_The_VIP"|"VIP_Assassinated"',
    "t_win": r'"Terrorists_Win"',
    "ct_win": r'"CTs_Win"',
    "nav_saved": r"Navigation file '.*' saved",
}
BAD = re.compile(r"Host_Error|Sys_Error|AddressSanitizer|Crash: signal|runtime error|SV_Error|"
                 r"Error parsing|can't find|Couldn't open|couldn't load|Bad entity|Cannot access|"
                 r"Could not find|ERROR: Failed to load|exceeded|overflow", re.I)
IGNORE = re.compile(r"gl_rmain\.c:930|uploading \*default|Navigation file not found|\.nav' file navigation|"
                    r"Invalid hostname|hpk_maxsize|BotChatter\.db|RIGMARK|game already defined")


def ag_modes():
    """The launcher's ag_modes table and AG base, as WriteAgModes writes them."""
    src = open(LAUNCHER).read()
    macros = dict((m.group(1), "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(2))))
                  for m in re.finditer(r'#define (AG_\w+)\s*\\?\n?((?:.*\\\n)*.*)', src))
    def cstr(expr):
        out = ""
        for tok in re.finditer(r'"((?:[^"\\]|\\.)*)"|\b(AG_\w+)\b', expr):
            out += tok.group(1) if tok.group(1) is not None else macros[tok.group(2)]
        return out.encode().decode("unicode_escape")
    table = src[src.index("ag_modes[] ="):src.index("NUM_AG_MODES")]
    modes = []
    for m in re.finditer(r'\{ "(\w+)",\s*"([^"]*)",\s*"([^"]*)",\s*(.*?)\},?\n', table, re.S):
        modes.append((m.group(1), m.group(2), m.group(3), cstr(m.group(4))))
    base = src[src.index("kAgBase ="):]
    base = base[:base.index(";")]
    base = "".join(re.findall(r'@"((?:[^"\\]|\\.)*)"', base)).encode().decode("unicode_escape")
    return modes, base


def write_ag_modes(agdir):
    modes, base = ag_modes()
    d = os.path.join(agdir, "gamemodes")
    os.makedirs(d, exist_ok=True)
    for name, title, about, settings in modes:
        # as WriteAgModes: the AG HUD holds the name in 16 bytes
        title = title if len(title) < 16 else name.upper()
        with open(os.path.join(d, "mm_%s.cfg" % name), "w") as f:
            f.write("// %s\n// %s\n%s%s" % (title, about, base, settings))
    return [m[0] for m in modes]


class Tour:
    def __init__(self, a):
        self.a = a
        self.summary = open(os.path.join(a.out, "summary.tsv"), "a")

    def problems(self, lines):
        return [s for s in lines if BAD.search(s) and not IGNORE.search(s)]

    def count(self, lines, pats):
        return dict((k, sum(1 for s in lines if re.search(p, s))) for k, p in pats.items())

    def row(self, lap, game, m, mode, result, extra):
        self.summary.write("%d\t%s\t%s\t%s\t%s\t%s\n" % (lap, game, m, mode, result, extra))
        self.summary.flush()


def run_cs(a, t):
    maps = a.maps.split(",") if a.maps else CS_MAPS
    rig = Rig(a.root, a.out, "cstrike", extra=["-dll", "@cs", "+maxplayers", str(a.bots + 2)] + a.args.split())
    rig.pump(8); rig.wait_mark(180)
    for c in ["bot_join_after_player 0", "mp_roundtime %s" % a.roundtime, "mp_freezetime 2",
              "mp_timelimit 0", "mp_maxrounds 0", "mp_winlimit 0", "mp_autoteambalance 1", "log on", "mp_logecho 1"] + a.cmd:
        rig.send(c)
    rig.sample(0, "-", "menu")
    for lap in range(1, a.laps + 1):
        for m in maps:
            start = len(rig.lines)
            rig.send("bot_kick"); rig.send("map " + m)
            if not rig.wait_mark(300):
                t.row(lap, "cs", m, "-", "DIED", ""); return
            rig.pump(3)
            rig.sample(lap, m, "loaded")
            rig.send("bot_quota %d" % a.bots); rig.send("jointeam 6")
            # nav generation, then rounds
            ends = 0; deadline = time.time() + a.maptime
            while time.time() < deadline:
                if not rig.pump(5):
                    break
                # rounds played: Round_Ends after a Round_Start (the restarts
                # of "Game_Commencing" end rounds that never started)
                ends = played = 0
                for s in rig.lines[start:]:
                    if 'World triggered "Round_Start"' in s:
                        played = 1
                    elif played and 'World triggered "Round_End"' in s:
                        ends += 1
                if ends >= a.rounds:
                    break
            if rig.p.poll() is not None:
                t.row(lap, "cs", m, "-", "DIED", ""); return
            rig.sample(lap, m, "rounds")
            lines = rig.lines[start:]
            c = t.count(lines, CS_EVENTS)
            bots = len(set(re.findall(r'"([^"<]+)<\d+><ID_BOT><', "\n".join(lines))))
            probs = t.problems(lines)
            for s in probs:
                rig.event("%s: %s" % (m, s))
            ok = ends >= a.rounds and c["kills"] > 0 and bots >= a.bots
            t.row(lap, "cs", m, "-", "ok" if ok and not probs else ("PROBLEMS" if probs else "INCOMPLETE"),
                  " ".join("%s=%d" % kv for kv in c.items() if kv[1]) + " bots=%d problems=%d" % (bots, len(probs)))
        rig.sample(lap, "-", "lapend")
    rig.event("exit code %s" % rig.quit())


AG_EVENTS = {
    "kills": r'" killed "|killed .* with ',
    "suicides": r'committed suicide',
    "joined": r'entered the game',
    "gungame": r'(?i)gun ?game|level up|next weapon',
    "round": r'(?i)round|match',
    "map_change": r'changelevel|Spawn Server',
}


def run_ag(a, t):
    names = write_ag_modes(os.path.join(a.root, "ag"))
    modes = a.modes.split(",") if a.modes else ["mm_" + n for n in names]
    maps = a.maps.split(",") if a.maps else ["boot_campx"]
    rig = Rig(a.root, a.out, "ag", extra=["-dll", "@ag", "+maxplayers", "8"] + a.args.split())
    rig.pump(8); rig.wait_mark(180)
    for c in ["log on", "mp_logecho 1"] + a.cmd:
        rig.send(c)
    rig.sample(0, "-", "menu")
    for lap in range(1, a.laps + 1):
        for mode in modes:
            for m in maps:
                start = len(rig.lines)
                rig.send("sv_ag_gamemode " + mode)
                rig.send("map " + m)
                if not rig.wait_mark(300):
                    t.row(lap, "ag", m, mode, "DIED", ""); return
                rig.pump(3)
                for b in range(a.bots):
                    rig.send("addbot" if not a.botcmd else a.botcmd)
                rig.pump(a.dwell)
                if rig.p.poll() is not None:
                    t.row(lap, "ag", m, mode, "DIED", ""); return
                rig.sample(lap, m + ":" + mode, "played")
                out = rig.output_since("status") + rig.output_since("sv_ag_gametype") + rig.output_since("sv_gravity")
                lines = rig.lines[start:]
                probs = t.problems(lines)
                for s in probs:
                    rig.event("%s %s: %s" % (m, mode, s))
                c = t.count(lines, AG_EVENTS)
                gt = [s for s in out if "sv_ag_gametype" in s or "sv_gravity" in s]
                t.row(lap, "ag", m, mode, "PROBLEMS" if probs else "loaded",
                      " ".join("%s=%d" % kv for kv in c.items() if kv[1]) + " | " + " ; ".join(x.split("]", 1)[-1].strip() for x in gt))
        rig.sample(lap, "-", "lapend")
    rig.event("exit code %s" % rig.quit())


def run_coop(a, t):
    maps = a.maps.split(",") if a.maps else COOP_MAPS
    rig = Rig(a.root, a.out, "valve", extra=["-dll", "@hlcoop", "+maxplayers", "4", "+coop", "1", "+deathmatch", "0"] + a.args.split())
    rig.pump(8); rig.wait_mark(180)
    for c in a.cmd:
        rig.send(c)
    rig.sample(0, "-", "menu")
    for lap in range(1, a.laps + 1):
        for m in maps:
            start = len(rig.lines)
            rig.send("map " + m)
            if not rig.wait_mark(300):
                t.row(lap, "coop", m, "-", "DIED", ""); return
            rig.pump(a.dwell)
            if rig.p.poll() is not None:
                t.row(lap, "coop", m, "-", "DIED", ""); return
            rig.sample(lap, m, "loaded")
            lines = rig.lines[start:]
            probs = t.problems(lines)
            for s in probs:
                rig.event("%s: %s" % (m, s))
            t.row(lap, "coop", m, "-", "PROBLEMS" if probs else "loaded", "problems=%d" % len(probs))
        rig.sample(lap, "-", "lapend")
    rig.event("exit code %s" % rig.quit())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("out"); ap.add_argument("game", choices=["cs", "ag", "coop"])
    ap.add_argument("--maps", default="")
    ap.add_argument("--modes", default="")
    ap.add_argument("--laps", type=int, default=1)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--roundtime", default="1")
    ap.add_argument("--bots", type=int, default=10)
    ap.add_argument("--botcmd", default="")
    ap.add_argument("--maptime", type=float, default=420, help="CS: most seconds on one map")
    ap.add_argument("--dwell", type=float, default=30)
    ap.add_argument("--cmd", action="append", default=[])
    ap.add_argument("--args", default="", help="more engine arguments, e.g. \"-port 27041\"")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t = Tour(a)
    {"cs": run_cs, "ag": run_ag, "coop": run_coop}[a.game](a, t)


if __name__ == "__main__":
    main()
