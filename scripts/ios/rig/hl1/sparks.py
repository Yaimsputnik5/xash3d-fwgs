import os, sys,time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
W,OUT=sys.argv[1],sys.argv[2]
r=Rig(W,OUT,extra=['+sv_enttools_enable','1'])
r.pump(8); r.wait_mark(180)
r.send('map c0a0b'); r.wait_mark(300); r.send('god')
ok=r.pump(45) and r.wait_mark(30)
r.event('SPARKS alive=%s' % ok)
r.quit(20)
