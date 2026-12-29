#!/usr/bin/env python3
"""trigwalk.py W OUT MAP[,MAP...]: per map, god+notarget, then put the
player inside every trigger_once/trigger_multiple in BSP order and wait
DWELL s: a rough play-through that fires the map's scripts. Logs per
trigger the sentences/sounds and suspicious console lines to walk.tsv."""
import sys, re, os, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
from bspents import ents, models
W, OUT, MAPS = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
DWELL = float(os.environ.get('DWELL', '3'))
A = re.compile(r'\x1b\[[0-9;]*m')
BAD = re.compile(r'error|warning|can\'t|couldn\'t|not found|missing|failed|invalid|bad |overflow|AddressSanitizer|leak', re.I)
r = Rig(W, OUT, extra=['+sv_enttools_enable', '1', '+sv_enttools_maxfire', '100', '+developer', '2'])
r.pump(8); r.wait_mark(180)
res = open(OUT + '/walk.tsv', 'a')
D = W + '/valve/maps/'
def curmap():
    for s in r.output_since('ent_info 0'):
        m = re.search(r'model: maps/(\w+)\.bsp', A.sub('', s))
        if m: return m.group(1)
    return '?'
for MAP in MAPS:
    E, M = ents(D + MAP + '.bsp'), models(D + MAP + '.bsp')
    r.send('map ' + MAP); r.wait_mark(300); r.send('god'); r.send('notarget'); r.pump(2)
    n0 = len(r.lines)
    tot_s = tot_b = 0
    for e in E:
        if e.get('classname') not in ('trigger_once', 'trigger_multiple') or not e.get('model', '').startswith('*'): continue
        lo, hi = M[int(e['model'][1:])]
        c = [(lo[i] + hi[i]) / 2 for i in range(3)]
        c[2] = min(hi[2] - 1, lo[2] + 37)
        a = len(r.lines)
        r.send('ent_fire 1 set origin "%.0f %.0f %.0f"' % tuple(c)); r.pump(DWELL); r.wait_mark(60)
        L = [re.sub(r'^\[[0-9:]+\] ', '', A.sub('', s).rstrip()) for s in r.lines[a:]]
        snd = [s.split()[-1] for s in L if s.startswith('RIGSND')]
        sen = [x for x in snd if x.startswith('!')]
        bad = [s for s in L if BAD.search(s) and 'RIGMARK' not in s and not s.startswith('RIGSND') and 'ent_fire' not in s]
        tot_s += len(sen); tot_b += len(bad)
        res.write('%s\t%s\t%s\t%s\tsounds=%d sentences=%s bad=%s\n' % (MAP, e['model'], e.get('target', ''), e.get('targetname', ''), len(snd), ','.join(sen), ' | '.join(sorted(set(bad)))[:600]))
        res.flush()
        m = curmap()
        if m != MAP: res.write('%s\tLEFT to %s\n' % (MAP, m)); break
    res.write('%s\tTOTAL sentences=%d bad=%d\n' % (MAP, tot_s, tot_b)); res.flush()
r.quit(20)
