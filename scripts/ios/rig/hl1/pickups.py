#!/usr/bin/env python3
"""Per map: map, god, give item_suit, then for each item_*/weapon_*/ammo_*
lying in the map (has a w_ model): health 50, player onto it, 0.6 s; did it
go (entity freed or its model gone) and which sounds played. pickups.tsv."""
import sys, re, os, time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
W, OUT, MAPS = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
A = re.compile(r'\x1b\[[0-9;]*m')
res = open(os.path.join(OUT, 'pickups.tsv'), 'a')
def items(r):
    out = {}
    for s in r.output_since('ent_list', 120):
        s = A.sub('', s).rstrip()
        m = re.search(r'\]\s+(\d+) origin: (\S+) (\S+) (\S+)\s+\d+ borigin.*class: ((?:item|weapon|ammo)_\w+)(.*)', s)
        if m and 'model: models/w_' in s or (m and 'model: models/' in s and m.group(5).startswith(('item_', 'ammo_'))):
            out[int(m.group(1))] = (m.group(5), tuple(float(x) for x in m.group(2, 3, 4)), 'name:' in s)
    return out
r = Rig(W, OUT, extra=['+sv_enttools_enable', '1', '+sv_enttools_maxfire', '100'])
r.pump(8); r.wait_mark(180)
for m in MAPS:
    r.send('map ' + m); r.wait_mark(300); r.send('god'); r.send('notarget'); r.pump(2)
    it = items(r)
    if not any(c == 'item_suit' for c, o, n in it.values()):
        r.send('give item_suit'); r.pump(1)
    got, left = [], []
    for i, (c, o, named) in sorted(it.items()):
        r.send('ent_fire 1 health 50')
        l0 = len(r.lines)
        r.send('ent_fire 1 set origin "%g %g %g"' % (o[0], o[1], o[2] + 36))
        r.pump(0.6); r.wait_mark()
        now = items(r)
        snd = sorted({A.sub('', s).split()[-1] for s in r.lines[l0:] if 'RIGSND' in s and ('items/' in s or 'pickup' in s or 'gunpickup' in s or 'ammopickup' in s or '!HEV' in s or 'fvox' in s)})
        (left if i in now else got).append('%s%s%s' % (c, '(named)' if named else '', ' at %g %g %g' % o if i in now else ' ' + ','.join(snd)))
    res.write('%s\titems=%d taken=%d left=%d\tleft: %s\n' % (m, len(it), len(got), len(left), '; '.join(left)))
    res.write('%s\ttaken: %s\n' % (m, '; '.join(got)))
    res.flush()
r.quit()
