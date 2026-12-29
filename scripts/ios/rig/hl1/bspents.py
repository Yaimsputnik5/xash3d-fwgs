import struct,sys,re
def ents(path):
    d=open(path,'rb').read()
    v,=struct.unpack_from('<i',d,0)
    off,ln=struct.unpack_from('<ii',d,4)
    txt=d[off:off+ln].decode('latin1')
    if '{' not in txt[:10]:
        off,ln=struct.unpack_from('<ii',d,12); txt=d[off:off+ln].decode('latin1')
    out=[]
    for blk in re.findall(r'\{([^{}]*)\}',txt):
        out.append(dict(re.findall(r'"([^"]*)"\s*"([^"]*)"',blk)))
    return out
if __name__=='__main__':
    for p in sys.argv[1:]:
        m=p.split('/')[-1][:-4]
        e=ents(p)
        for x in e:
            if x.get('classname')=='trigger_changelevel':
                print(m,'->',x.get('map'),'lm=',x.get('landmark'),'tn=',x.get('targetname',''),'flags=',x.get('spawnflags','0'))

def models(path):
    """brush model bounds: list of (mins, maxs) indexed by model number"""
    d = open(path, 'rb').read()
    off, ln = struct.unpack_from('<ii', d, 4 + 14 * 8)
    out = []
    for i in range(ln // 64):
        f = struct.unpack_from('<9f', d, off + i * 64)
        out.append((f[0:3], f[3:6]))
    return out

def entry_point(mapA, trigA, mapB, lmname, D):
    """a point inside mapA's trigger_changelevel trigA (an entity dict) that,
    carried to mapB through landmark lmname, is outside every
    trigger_changelevel of mapB: where a player walking in would land
    without touching the way back. None if there is none."""
    ea, eb = ents(D + mapA + '.bsp'), ents(D + mapB + '.bsp')
    ma, mb = models(D + mapA + '.bsp'), models(D + mapB + '.bsp')
    la = [e for e in ea if e.get('classname') == 'info_landmark' and e.get('targetname') == lmname]
    lb = [e for e in eb if e.get('classname') == 'info_landmark' and e.get('targetname') == lmname]
    if not la or not lb: return None
    oa = [float(x) for x in la[0]['origin'].split()]; ob = [float(x) for x in lb[0]['origin'].split()]
    lo, hi = ma[int(trigA['model'][1:])]
    backs = []
    for e in eb:
        if e.get('classname') == 'trigger_changelevel':
            bl, bh = mb[int(e['model'][1:])]
            backs.append(([bl[i] - ob[i] + oa[i] for i in range(3)], [bh[i] - ob[i] + oa[i] for i in range(3)]))
    best = None
    N = 8
    for i in range(N + 1):
        for j in range(N + 1):
            for k in range(N + 1):
                p = [lo[0] + (hi[0] - lo[0]) * (0.1 + 0.8 * i / N), lo[1] + (hi[1] - lo[1]) * (0.1 + 0.8 * j / N), lo[2] + (hi[2] - lo[2]) * (0.1 + 0.8 * k / N)]
                # player hull: 16 out in xy, 36 down / 36 up
                inside = any(all(p[a] + 16 > bl[a] and p[a] - 16 < bh[a] for a in (0, 1)) and p[2] + 36 > bl[2] and p[2] - 36 < bh[2] for bl, bh in backs)
                if not inside:
                    # prefer the lowest such point nearest the trigger's centre in xy
                    c = abs(p[0] - (lo[0] + hi[0]) / 2) + abs(p[1] - (lo[1] + hi[1]) / 2) + (p[2] - lo[2]) * 4
                    if best is None or c < best[0]: best = (c, p)
    return best[1] if best else None
