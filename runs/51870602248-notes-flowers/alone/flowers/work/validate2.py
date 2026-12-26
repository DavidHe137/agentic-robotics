import os

LDRAW = 'ldraw'

def read(path):
    with open(path, 'rb') as f:
        data = f.read().decode('utf-8', errors='replace')
    return data.replace('\r\n', '\n').replace('\r', '\n').split('\n')

def resolve(fname, from_file):
    # relative paths are relative to the referencing file's directory
    cand = [fname, os.path.join(LDRAW, 'parts', fname), os.path.join(LDRAW, fname), os.path.join(LDRAW, 'p', fname), os.path.join(LDRAW, 'parts', 's', fname)]
    for c in cand:
        if os.path.exists(c): return c
    return None

seen, missing, queue = set(), [], ['model.ldr']
while queue:
    f = queue.pop()
    if f in seen: continue
    seen.add(f)
    if not os.path.exists(f): missing.append(f); continue
    for ln in read(f):
        ln = ln.strip()
        if not ln: continue
        t = ln.split()[0]
        if t == '1':
            fname = ln.split()[-1]
            r = resolve(fname, f)
            if r is None: missing.append(fname + ' (from ' + f + ')')
            elif r not in seen: queue.append(r)
        elif t not in ('0',):
            missing.append(f'FORBIDDEN type-{t} in {f}: {ln[:60]}')

print('distinct files in closure:', len(seen))
for v in sorted(seen): print('  ', v)
print()
print('missing/forbidden:', missing if missing else 'NONE')
