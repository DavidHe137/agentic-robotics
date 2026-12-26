import os, re, sys
root = 'ldraw'
pat = re.compile(r'^1\s+(\d+)\s+[-\d.eE]+\s+[-\d.eE]+\s+[-\d.eE]+\s+(.*?)\s+([^ ]+\.dat)\s*$', re.M)
# simpler: tokenize; first token '1', second color, then 3 floats, then 9 matrix floats, then filename
def parse(fname):
    refs = []
    with open(fname, 'r', errors='replace') as fh:
        for raw in fh:
            s = raw.strip()
            if not s or s.startswith('0'):
                continue
            toks = s.split()
            if toks and toks[0] == '1' and len(toks) >= 15:
                refs.append(toks[-1])
    return refs
seen = set()
missing = []
def visit(path, stack):
    abspath = os.path.normpath(path)
    if abspath in seen:
        return
    seen.add(abspath)
    if not os.path.isfile(abspath):
        missing.append(path)
        return
    for ref in parse(abspath):
        parent = os.path.dirname(abspath)
        cands = [os.path.join(parent, ref)]
        # search standard dirs
        for d in ['ldraw/parts', 'ldraw/p', 'ldraw/parts/s']:
            cands.append(os.path.join(d, ref))
        found = None
        for c in cands:
            if os.path.isfile(c):
                found = c
                break
        if found is None:
            missing.append(abspath + ' -> ' + ref)
            continue
        visit(found, stack + [ref])
for leaf in ['ldraw/parts/19119.dat', 'ldraw/parts/3742.dat']:
    visit(leaf, [leaf])
print('Missing:', missing if missing else 'NONE')
print('Total distinct files resolved:', len(seen))
for s in sorted(seen):
    print('  ', s)
