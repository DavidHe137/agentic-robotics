import re, os

LDRAW = 'ldraw'

class Part:
    def __init__(self, path):
        self.path = path
        self.desc = ''
        self.lines = []
        self.bounds = None  # (minx,miny,minz,maxx,maxy,maxz)
    def parse(self):
        with open(self.path, 'r', errors='replace') as f:
            lines = f.readlines()
        for ln in lines:
            ln = ln.strip()
            if not ln: continue
            if ln[0] == '0':
                # comment/metadata
                parts = ln.split(None, 1)
                if len(parts) == 2:
                    kind, rest = parts[0], parts[1]
                    if kind == 'Name':
                        self.name = rest.strip()
                    elif kind == 'Name:':
                        pass
                # first line without leading space is description
                if not self.desc:
                    desc = ln
                    m = re.match(r'0\s+(.*)', ln)
                    if m and not m.group(1).startswith('Name'):
                        self.desc = m.group(1).strip()
                continue
            if ln[0] in '1234':
                self.lines.append(ln)
            elif ln[0] == '0':
                pass
        # compute bounds by recursively resolving
        self._resolve(self.path)
        return self

    def _resolve(self, path):
        # find description
        pass

def resolve(fname, refdir):
    # returns absolute path for a referenced file
    if os.path.isabs(fname):
        return fname
    # try as relative to refdir
    cand = os.path.normpath(os.path.join(refdir, fname))
    if os.path.exists(cand):
        return cand
    # try in parts/ dir
    cand = os.path.normpath(os.path.join(LDRAW, 'parts', fname))
    if os.path.exists(cand):
        return cand
    # try in parts/s/
    cand = os.path.normpath(os.path.join(LDRAW, 'parts', 's', fname))
    if os.path.exists(cand):
        return cand
    # try in p/ (primitive) dir
    cand = os.path.normpath(os.path.join(LDRAW, 'p', fname))
    if os.path.exists(cand):
        return cand
    cand = os.path.normpath(os.path.join(LDRAW, 'p', fname.replace('\\','/')))
    if os.path.exists(cand):
        return cand
    # try direct in parts/
    cand = os.path.normpath(os.path.join(LDRAW, 'parts', os.path.basename(fname)))
    if os.path.exists(cand):
        return cand
    return None

if __name__ == '__main__':
    import sys
    print("ready")
