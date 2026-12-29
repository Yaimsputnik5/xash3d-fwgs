#!/usr/bin/env python3
"""Start a map and let the game run on its own (god, notarget): logs each
level change the game makes by itself, with time and memory, until the
map named last is reached or the time runs out. For the tram ride."""
import sys, re, time, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
W, OUT, START, STOP, LIMIT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
extra = sys.argv[6:]
ANSI = re.compile(r'\x1b\[[0-9;]*m')
r = Rig(W, OUT, extra=['+sv_enttools_enable', '1', '+sv_enttools_maxfire', '100'] + extra)
r.pump(8); r.wait_mark(180)
def curmap():
    for s in r.output_since('ent_info 0'):
        m = re.search(r'model: maps/(\w+)\.bsp', ANSI.sub('', s))
        if m: return m.group(1)
    return ''
r.send('map ' + START); r.wait_mark(300); r.send('god'); r.send('notarget')
t0 = time.time(); cur = START; r.sample(0, START, 'start')
while time.time() - t0 < LIMIT:
    if not r.pump(3): r.event('game exited'); break
    m = curmap()
    if m and m != cur:
        r.event('RIDE %.0fs %s -> %s' % (time.time() - t0, cur, m)); cur = m
        r.sample(0, m, 'arrived')
        if m == STOP: break
r.event('RIDE end at %s after %.0fs' % (cur, time.time() - t0))
r.quit()
