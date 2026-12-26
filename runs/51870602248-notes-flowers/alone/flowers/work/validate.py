import os, re

LDRAW = 'ldraw'

def read(path):
    with open(path, 'rb') as f:
        data = f.read().decode('utf-8', errors='replace')
    return data.replace('\r\n', '\n').replace('\r', '\n').split('\n')

def leaf_refs(lines):
    refs = []
    for ln in lines:
        ln = ln.strip()
        if not ln: continue
        parts = ln.split()
        if parts[0] == '1':
            # type-1: color x y z matrix(9) filename  -> need split carefully
            # filename may contain no spaces
            refs.append((int(parts[0]), parts[-1], ln))
    return refs

seen = set()
missing = []
queue = ['model.ldr']
visited = []
while queue:
    f = queue.pop()
    if f in seen: continue
    seen.add(f)
    visited.append(f)
    if not os.path.exists(f):
        missing.append(f); continue
    for ln in read(f):
        ln = ln.strip()
        if not ln: continue
        t = ln.split()[0]
        if t == '1':
            fname = ln.split()[-1]
            # resolve filename relative to ldraw/parts? model.ldr references bare filenames -> parts/
            if not os.path.exists(fname):
                fname_p = os.path.join(LDRAW, 'parts', fname)
                fname_b = os.path.join(LDRAW, fname)
                if os.path.exists(fname_p):
                    fname = fname_p
                elif os.path.exists(fname_b):
                    fname = fname_b
                else:
                    # try parts/subfolder
                    fname_s = os.path.join(LDRAW, 'parts', 's', fname)
                    if os.path.exists(fname_s): fname = fname_s
                    else:
                        missing.append(fname + ' (from ' + f + ')'); continue
            if fname != f:
                queue.append(fname)
        elif t in ('2','3','4','5'):
            pass  # not allowed, but check separately

# check model.ldr for forbidden line types
forbidden = []
for ln in read('model.ldr'):
    ln = ln.strip()
    if not ln: continue
    t = ln.split()[0]
    if t not in ('0','1'):
        forbidden.append((t, ln[:80]))

print('== model.ldr type check ==')
print('forbidden lines:', forbidden if forbidden else 'NONE')

print('\n== leaf closure ==')
print('unique files referenced (incl. leaves):', len(seen))
for v in sorted(seen): print('  ', v)
print('missing:', missing if missing else 'NONE')
