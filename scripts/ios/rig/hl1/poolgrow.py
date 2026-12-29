#!/usr/bin/env python3
"""poolgrow.py W OUT N MAP...: load the maps N times round, memlist after each round."""
import sys, os, re
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
W, OUT, N, MAPS = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
A = re.compile(r'\x1b\[[0-9;]*m')
r = Rig(W, OUT); r.pump(8); r.wait_mark(180)
f = open(OUT + '/pools.txt', 'w')
for i in range(N):
    for m in MAPS:
        r.send('map ' + m); r.wait_mark(300); r.pump(2)
    for s in r.output_since('memlist', 30): f.write('%d %s\n' % (i, A.sub('', s).rstrip()))
    f.flush()
r.quit(20)
