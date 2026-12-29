import os, sys,re,time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), '/home/rig']
from drive import Rig
W,OUT,MAP,SOAK=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]); names=sys.argv[5:]
A=re.compile(r'\x1b\[[0-9;]*m')
r=Rig(W,OUT,extra=['+sv_enttools_enable','1'])
r.pump(8); r.wait_mark(180)
r.send('map '+MAP); r.wait_mark(300); r.send('god'); r.pump(SOAK)
def grab():
    out={}
    for n in names:
        d={}
        for s in r.output_since('ent_info '+n):
            m=re.search(r'\] (origin|angles|borigin|health|class): (.*)',A.sub('',s))
            if m: d[m.group(1)]=m.group(2).strip()
        out[n]=d
    return out
r.send('pause'); r.wait_mark(); a=grab()
r.send('save slp'); r.wait_mark(); r.send('load slp'); r.send('pause'); r.wait_mark(300); b=grab()
r.send('pause'); r.pump(3); r.send('pause'); r.wait_mark(); c=grab()
for n in names: print(n,'\n  before',a[n],'\n  load  ',b[n],'\n  +3s   ',c[n])
r.quit(20)
