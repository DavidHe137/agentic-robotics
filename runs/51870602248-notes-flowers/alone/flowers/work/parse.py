import os, sys, math
import numpy as np

LIB = "ldraw"

def parse_type1(path):
    refs = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line: continue
            if line.startswith("0"):
                continue
            toks = line.split()
            if toks[0] == "1":
                color = int(toks[1])
                x,y,z = float(toks[2]), float(toks[3]), float(toks[4])
                m = np.array([[float(t) for t in toks[5:8]],
                              [float(t) for t in toks[8:11]],
                              [float(t) for t in toks[11:14]]])
                fname = toks[14]
                refs.append({"color":color,"t":(x,y,z),"m":m,"file":fname})
            elif toks[0] in ("2","3","4","5"):
                pass  # geometry, skip
    return refs

def resolve_path(fname, base_dir):
    # first try ldraw/parts, then ldraw/p, then relative to base
    for cand in (os.path.join(LIB,"parts",fname), os.path.join(LIB,"p",fname), os.path.join(base_dir,fname), os.path.join(LIB,fname)):
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError(fname)

def transform_of(ref):
    M = np.eye(4)
    M[:3,:3] = ref["m"]
    M[:3,3] = ref["t"]
    return M

def transform_world(path, seen=None):
    """Compute root-frame transform of fname relative to its parent.
    Returns list of (depth, color, world_matrix, file, rel_info) for type-1 refs found within the nested file contents.
    """
    if seen is None: seen = set()
    abs_path = os.path.abspath(path)
    if abs_path in seen:
        return []
    seen.add(abs_path)
    root_M = np.eye(4)
    out = [(0, None, np.eye(4), os.path.basename(path))]
    base_dir = os.path.dirname(path)
    for r in parse_type1(path):
        try:
            child_path = resolve_path(r["file"], base_dir)
        except FileNotFoundError as e:
            out.append((1, r["color"], transform_of(r), f"MISSING:{r['file']}"))
            continue
        child_M = transform_world(child_path, seen)  # returns this file's own root transform? no
        # we need the transform of child recursively
        out.append((1, r["color"], transform_of(r), r["file"]))
    return out

def main():
    f = sys.argv[1]
    # print type-1 refs of top-level and their transforms (root-frame)
    for r in parse_type1(f):
        m = r["m"]
        print(f"color={r['color']:3d} t=({r['t'][0]:8.3f},{r['t'][1]:8.3f},{r['t'][2]:8.3f}) file={r['file']}")
        print("   M=\n" + "\n".join("   " + " ".join(f"{v:8.3f}" for v in row) for row in m))

if __name__ == "__main__":
    main()
