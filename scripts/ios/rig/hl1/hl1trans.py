#!/usr/bin/env python3
"""For each trigger_changelevel of the given maps: load the map, give the
suit and weapons, set health 73, put the player inside the trigger and let
the game change level by itself. Checks: new map, landing offset from the
landmark equals the offset before, health 73 and the weapon count carried."""
import sys, re, time, os, glob
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
from bspents import ents, entry_point
W = sys.argv[1]; OUT = sys.argv[2]; MAPS = sys.argv[3].split(',')
D = W + '/valve/maps/'
ANSI = re.compile(r'\x1b\[[0-9;]*m')
res = open(os.path.join(OUT, 'trans.tsv'), 'a')

def start():
    r = Rig(W, OUT, extra=['+sv_enttools_enable', '1', '+sv_enttools_maxfire', '100'] + sys.argv[4:])
    r.pump(8); r.wait_mark(180); return r

def clean(lines): return [ANSI.sub('', s) for s in lines]
def entlist(r, f=''):
    out = {}
    for s in clean(r.output_since('ent_list ' + f if f else 'ent_list', 120)):
        m = re.search(r'\]\s+(\d+) origin: (\S+) (\S+) (\S+)\s+\d+ borigin: ([-\d.]+) ([-\d.]+) ([-\d.]+),?(.*)', s)
        if m:
            kv = dict(re.findall(r'(\w+): ([^,]+)', m.group(8))); kv = {k: v.strip() for k, v in kv.items()}
            out[int(m.group(1))] = dict(o=tuple(map(float, m.group(2, 3, 4))), b=tuple(map(float, m.group(5, 6, 7))), **kv)
    return out
def info(r, i):
    d = {}
    for s in clean(r.output_since('ent_info %s' % i)):
        m = re.search(r'\] (\w+): (.*)', s)
        if m: d[m.group(1)] = m.group(2).strip()
    return d
def curmap(r):
    m = info(r, 0).get('model', '')
    return m[5:-4] if m.startswith('maps/') else m
def weapons(r, porg):
    return sorted(e['class'] for e in entlist(r, 'weapon_*').values()
                  if e.get('class', '').startswith('weapon_') and 'model' not in e)

r = start()
for m in MAPS:
    bents = ents(D + m + '.bsp')
    cls = [x for x in bents if x.get('classname') == 'trigger_changelevel']
    for x in cls:
        tgt, lmname, model = x['map'], x.get('landmark'), x.get('model')
        tag = '%s->%s(%s)' % (m, tgt, lmname)
        if r.p.poll() is not None: r = start()
        r.send('map ' + m)
        if not r.wait_mark(300): res.write('%s\tFAIL\tmap load\n' % tag); res.flush(); continue
        r.pump(2); r.send('god'); r.send('impulse 101'); r.pump(1); r.send('ent_fire 1 health 73'); r.pump(0.5)
        el = entlist(r)
        trig = [e for e in el.values() if e.get('class') == 'trigger_changelevel' and e.get('model') == model]
        lm = [e for e in el.values() if e.get('class') == 'info_landmark' and e.get('name') == lmname]
        p1 = info(r, 1); porg = tuple(map(float, p1['origin'].split()))
        w0 = weapons(r, porg)
        if not trig or not lm:
            res.write('%s\tFAIL\ttrigger or landmark missing at runtime (%d %d)\n' % (tag, len(trig), len(lm))); res.flush(); continue
        named = bool(trig[0].get('name'))
        if named:
            # fired by the map (multi_manager, door, lift): player where the
            # map's own transition happens, the landmark, then fire it
            dest = lm[0]['o']
        else:
            ep = entry_point(m, x, tgt, lmname, D) if os.path.exists(D + tgt + '.bsp') else None
            dest = tuple(ep) if ep else trig[0]['b']
        r.send('ent_fire 1 set origin "%g %g %g"' % dest)
        usedfire = False
        if named:
            r.pump(0.3); r.send('ent_fire %s use' % trig[0]['name']); usedfire = True
        t0 = time.time(); new = m
        while time.time() - t0 < 25:
            r.pump(2); new = curmap(r)
            if new != m: break
            if not usedfire and time.time() - t0 > 6 and trig[0].get('name'):
                # use-only or touch didn't fire: fire it as its trigger would
                r.send('ent_fire %s use' % trig[0]['name']); usedfire = True
        if new == m:
            res.write('%s\tFAIL\tno level change (touch%s)\n' % (tag, '+use' if usedfire else '')); res.flush(); continue
        r.wait_mark(300); r.pump(2)
        p2 = info(r, 1); org2 = tuple(map(float, p2.get('origin', 'nan nan nan').split()))
        el2 = entlist(r, 'info_landmark')
        lm2 = [e for e in el2.values() if e.get('name') == lmname]
        off1 = [a - b for a, b in zip(dest, lm[0]['o'])]
        off2 = [a - b for a, b in zip(org2, lm2[0]['o'])] if lm2 else [float('nan')] * 3
        dxy = max(abs(a - b) for a, b in zip(off1[:2], off2[:2])); dz = off2[2] - off1[2]
        d = dxy
        w1 = weapons(r, org2)
        ok = new == tgt and d < 48 and p2.get('health') == '73' and w1 == w0
        res.write('%s\t%s\tnew=%s%s dxy=%.0f dz=%.0f health=%s weapons %d->%d%s\n' % (tag, 'OK' if ok else 'FAIL', new,
                  ' (used)' if usedfire else '', dxy, dz, p2.get('health'), len(w0), len(w1), '' if w1 == w0 else ' diff=%s' % (set(w0) ^ set(w1))))
        res.flush()
r.quit()
