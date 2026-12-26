import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import Parser, find_part

class StudLister:
    def __init__(self, lib):
        self.lib = lib
        self.cache = {}

    def load_raw(self, filename):
        path = find_part(filename, self.lib)
        if path is None:
            return None
        if filename in self.cache: return self.cache[filename]
        entries = []
        with open(path, errors='replace') as f:
            for raw in f:
                parts = raw.split()
                if not parts: continue
                if parts[0] == '1':
                    color = parts[1]
                    tx,ty,tz = float(parts[2]), float(parts[3]), float(parts[4])
                    rows = []
                    for r in range(3):
                        rows.append((float(parts[5+r*3]), float(parts[6+r*3]), float(parts[7+r*3])))
                    # filename is last >= 1 token; join from first token that resolves
                    fname = None
                    for j in range(14, len(parts)):
                        cand = ' '.join(parts[j:])
                        if find_part(cand, os.path.dirname(path)):
                            fname = cand; break
                    if fname is None:
                        fname = ' '.join(parts[14:])
                    entries.append((color, (tx,ty,tz), rows, fname))
        self.cache[filename] = entries
        return entries

    def collect(self, filename, tx, ty, tz, rows, depth=0):
        entries = self.load_raw(filename)
        if entries is None: return
        for color, (cx,cy,cz), rrows, fname2 in entries:
            hx = rows[0][0]*cx + rows[1][0]*cy + rows[2][0]*cz + tx
            hy = rows[0][1]*cx + rows[1][1]*cy + rows[2][1]*cz + ty
            hz = rows[0][2]*cx + rows[1][2]*cy + rows[2][2]*cz + tz
            if os.path.basename(fname2).lower().startswith('stud'):
                yield (hx, hy, hz, color, fname2)
            else:
                m = [[0.0]*3 for _ in range(3)]
                for r in range(3):
                    for c in range(3):
                        m[r][c] = sum(rows[r][k]*rrows[k][c] for k in range(3))
                for w in self.collect(fname2, hx, hy, hz, m, depth+1):
                    yield w

def main():
    part = sys.argv[1]
    lib = sys.argv[2] if len(sys.argv)>2 else 'ldraw/parts'
    sl = StudLister(lib)
    items = list(sl.collect(part, 0,0,0, ((1,0,0),(0,1,0),(0,0,1))))
    for x,y,z,color,fname2 in items:
        print(f'  stud color={color} @ ({x:.1f},{y:.1f},{z:.1f})  [{os.path.basename(fname2)}]')

if __name__ == '__main__':
    main()
