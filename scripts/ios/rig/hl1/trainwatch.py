import os, sys,re,time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
W,OUT,MAP,NAME,T=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],float(sys.argv[5])
A=re.compile(r'\x1b\[[0-9;]*m')
r=Rig(W,OUT,extra=['+sv_enttools_enable','1'])
r.pump(8); r.wait_mark(180)
r.send('map '+MAP); r.wait_mark(300); r.send('god'); r.send('notarget')
t0=time.time()
while time.time()-t0<T:
    r.pump(4)
    o=[A.sub('',s) for s in r.output_since('ent_info '+NAME)]
    org=[s.split('] ',1)[1] for s in o if 'origin:' in s and 'borigin' not in s]
    p=[A.sub('',s) for s in r.output_since('ent_info 1')]
    porg=[s.split('] ',1)[1] for s in p if 'origin:' in s and 'borigin' not in s]
    mp=[A.sub('',s) for s in r.output_since('ent_info 0') if 'model:' in s]
    print('%4.0f train %s player %s %s'%(time.time()-t0,org[:1],porg[:1],mp[:1]),flush=True)
r.quit()
