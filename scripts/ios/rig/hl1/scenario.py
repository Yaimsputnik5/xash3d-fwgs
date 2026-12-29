#!/usr/bin/env python3
"""scenario.py W OUT MAP T step...: map MAP, god, then each step, then T s
of watching the current map every 2 s. Steps: 'cmd:<console command>',
'wait:<s>', 'at:<x y z>' (player origin), 'use:<model *N or name>'
(ent_fire <index> use, the player as activator)."""
import os, sys, re, time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
W, OUT, MAP, T = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
A = re.compile(r'\x1b\[[0-9;]*m')
r = Rig(W, OUT, extra=['+sv_enttools_enable', '1', '+sv_enttools_maxfire', '100', '+developer', '2'])
r.pump(8); r.wait_mark(180)
r.send('map ' + MAP); r.wait_mark(300); r.send('god'); r.pump(1)
def curmap():
    for s in r.output_since('ent_info 0'):
        m = re.search(r'model: maps/(\w+)\.bsp', A.sub('', s))
        if m: return m.group(1)
    return '?'
def find(sel):
    for s in r.output_since('ent_list', 120):
        s = A.sub('', s)
        m = re.search(r'\]\s+(\d+) origin.*', s)
        s = s.rstrip()
        if m and (('model: ' + sel + ',') in s or s.endswith('model: ' + sel) or ('name: %s,' % sel) in s or s.endswith('name: ' + sel)):
            return m.group(1)
for st in sys.argv[5:]:
    k, v = st.split(':', 1)
    if k == 'cmd': r.send(v)
    elif k == 'wait': r.pump(float(v))
    elif k == 'at': r.send('ent_fire 1 set origin "%s"' % v)
    elif k == 'use':
        i = find(v); r.event('SCEN use %s -> %s' % (v, i))
        if i: r.send('ent_fire %s use' % i)
    elif k == 'touch':
        a, b = v.split('|'); i = find(a); r.event('SCEN touch %s by %s -> %s' % (a, b, i))
        if i: r.send('ent_fire %s touch %s' % (i, b))
    elif k == 'mark':
        r.event('SCEN mark %s map=%s' % (v, curmap()))
    r.pump(0.3)
t0 = time.time(); last = MAP
while time.time() - t0 < T:
    r.pump(2); m = curmap()
    if m != last: r.event('SCEN %.0fs map %s -> %s' % (time.time() - t0, last, m)); last = m
r.event('SCEN end in %s' % last)
r.quit(20)
