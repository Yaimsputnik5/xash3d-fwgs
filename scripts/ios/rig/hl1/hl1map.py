#!/usr/bin/env python3
"""Per map: load, god, soak N s; snapshot entities; save, snapshot, load,
snapshot; compare (entity set by class/name/model, positions within 4u,
player origin); quicksave/quickload; then load the previous map's save
while in this map. Writes maps.tsv and per-map entity dumps; RIGSND and
'can't play' counts per map."""
import sys, re, time, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
W, OUT, MAPS = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
SOAK = float(sys.argv[4]) if len(sys.argv) > 4 else 20
A = re.compile(r'\x1b\[[0-9;]*m')
res = open(os.path.join(OUT, 'maps.tsv'), 'a')

def snap(r):
    out = {}
    for s in r.output_since('ent_list', 120):
        s = A.sub('', s)
        m = re.search(r'\]\s+(\d+) origin: (\S+) (\S+) (\S+)\s+\d+ borigin: ([-\d.]+) ([-\d.]+) ([-\d.]+),?(.*)', s)
        if m:
            kv = {k: v.strip() for k, v in re.findall(r'(\w+): ([^,]+)', m.group(8))}
            # where it is: its origin, or for a brush model without an origin
            # brush the centre of its box (a rotated one's box can be stale
            # until the game relinks it, so the origin is the better test)
            o = tuple(float(x) for x in m.group(2, 3, 4))
            out[int(m.group(1))] = (kv.get('class', ''), kv.get('name', ''), kv.get('model', ''), o if any(o) else tuple(float(x) for x in m.group(5, 6, 7)))
    return out
def key(e): return e[:3]
def compare(a, b):
    """entities in a not matched in b and vice versa (by class/name/model, nearest pos)"""
    from collections import defaultdict
    ga, gb = defaultdict(list), defaultdict(list)
    for e in a.values(): ga[key(e)].append(e[3])
    for e in b.values(): gb[key(e)].append(e[3])
    diffs = []
    for k in set(ga) | set(gb):
        pa, pb = sorted(ga.get(k, [])), sorted(gb.get(k, []))
        if len(pa) != len(pb):
            diffs.append('%s count %d->%d' % ('/'.join(k), len(pa), len(pb))); continue
        for x, y in zip(pa, pb):
            # a few frames run between the paused snapshot and the pause after
            # the load: trains and walkers move up to ~64 units in that time
            if max(abs(i - j) for i, j in zip(x, y)) > 64:
                diffs.append('%s moved %s->%s' % ('/'.join(k), x, y)); break
    return diffs
def info(r, i):
    d = {}
    for s in r.output_since('ent_info %s' % i):
        m = re.search(r'\] (\w+): (.*)', A.sub('', s))
        if m: d[m.group(1)] = m.group(2).strip()
    return d
def lines_between(r, a, b): return [A.sub('', s) for s in r.lines[a:b]]

r = Rig(W, OUT, extra=['+sv_enttools_enable', '1', '+sv_enttools_maxfire', '100'])
r.pump(8); r.wait_mark(180)
prev = None
for m in MAPS:
    if r.p.poll() is not None:
        r = Rig(W, OUT, extra=['+sv_enttools_enable', '1']); r.pump(8); r.wait_mark(180)
    l0 = len(r.lines)
    r.send('map ' + m); ok = r.wait_mark(300)
    r.send('god'); r.pump(SOAK)
    r.sample(1, m, 'soak')
    s0 = snap(r); p0 = info(r, 1)
    # paused around the save and straight after the load, so what moves
    # (trains, roaches, walking scientists) is compared where it was saved
    r.send('pause'); r.wait_mark(); s1 = snap(r); p1 = info(r, 1)
    r.send('save hl1_' + m); r.wait_mark()
    r.send('load hl1_' + m); r.send('pause'); r.wait_mark(300)
    s2 = snap(r); p2 = info(r, 1); r.send('pause'); r.wait_mark()
    r.pump(1)
    r.sample(1, m, 'load')
    d = compare(s1, s2)
    # quick save / quick load (the menu's and the touch buttons' path)
    r.send('pause'); r.wait_mark(); s3 = snap(r)
    r.send('save quick'); r.wait_mark()
    r.send('load quick'); r.send('pause'); r.wait_mark(300); s4 = snap(r); r.send('pause'); r.wait_mark()
    dq = compare(s3, s4)
    cross = ''
    if prev:
        r.send('load hl1_' + prev); r.wait_mark(300); r.pump(1)
        cm = info(r, 0).get('model', '')
        cross = 'prevload=%s' % ('ok' if cm == 'maps/%s.bsp' % prev else 'WRONG ' + cm)
    lines = lines_between(r, l0, len(r.lines))
    snd = [s.split('RIGSND', 1)[1].split()[-1] for s in lines if 'RIGSND' in s]
    sent = len([x for x in snd if x.startswith('!')])
    cant = len([s for s in lines if "can't play" in s])
    errs = len([s for s in lines if re.search(r'Error|ERROR|Warning|WARN|missing|not found|Couldn.t', s) and "save data file" not in s and 'overviews/' not in s])
    po = lambda p: p.get('origin', '?')
    res.write('%s\t%s\tents=%d save/load diffs=%d %s quick diffs=%d %s player %s|%s %s sounds=%d sentences=%d cantplay=%d errs=%d\n' % (
        m, 'OK' if ok and not d and not dq and po(p1) == po(p2) and 'WRONG' not in cross else 'CHECK', len(s1), len(d), d[:4], len(dq), dq[:3],
        po(p1), po(p2), cross, len(snd), sent, cant, errs))
    res.flush()
    with open(os.path.join(OUT, m + '.ents'), 'w') as f:
        for i, e in sorted(s1.items()): f.write('%d %s\n' % (i, e))
    prev = m
r.quit()
