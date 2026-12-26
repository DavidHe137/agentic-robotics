import math

def read(path):
    with open(path,'rb') as f: d=f.read().decode()
    return d.replace('\r\n','\n').replace('\r','\n').split('\n')

def matvec(m, v):
    return (
        m[0]*v[0]+m[1]*v[1]+m[2]*v[2],
        m[3]*v[0]+m[4]*v[1]+m[5]*v[2],
        m[6]*v[0]+m[7]*v[1]+m[8]*v[2],
    )

# stem tip sphere centers: parse 19119.dat type-1 4-8sphe.dat lines
tips=[]
for ln in read('ldraw/parts/19119.dat'):
    ln=ln.strip()
    if not ln: continue
    p=ln.split()
    if p[0]=='1' and p[-1]=='4-8sphe.dat':
        tips.append((float(p[2]),float(p[3]),float(p[4])))
print('stem tips found:', len(tips))
for t in tips: print('  ', t)

flowers=[]
for ln in read('model.ldr'):
    ln=ln.strip()
    if not ln: continue
    p=ln.split()
    if p[0]=='1' and p[-1]=='3742.dat':
        x,y,z=float(p[2]),float(p[3]),float(p[4])
        m=[float(v) for v in p[5:14]]
        t=(x,y,z)
        ring=tuple(t[i]+matvec(m,(0,-4,0))[i] for i in range(3))
        flowers.append((p[1],ring))
print('flowers:', len(flowers))
for c,r in flowers: print('  ring center:', tuple(round(v,3) for v in r))

for i,(c,r) in enumerate(flowers):
    best=min(tips, key=lambda t: math.dist(t,r))
    print(f'flower {i+1}: nearest tip distance = {math.dist(best,r):.4f} mm')
