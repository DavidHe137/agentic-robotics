import sys

def read_ppm(path):
    with open(path,'rb') as f:
        data = f.read()
    lines = data.split(b'\n', 3)
    hdr = lines[1].split()
    w, h = int(hdr[0]), int(hdr[1])
    body = lines[3]
    return w, h, body

def ascii_art(path, cols=150, rows=75):
    w, h, body = read_ppm(path)
    out = []
    for r in range(rows):
        y = int((r + 0.5) * h / rows)
        line = []
        for c in range(cols):
            x = int((c + 0.5) * w / cols)
            i = (y * w + x) * 3
            R, G, B = body[i], body[i+1], body[i+2]
            # classify
            if R>225 and G>225 and B>225:
                ch = '.'  # background
            elif abs(R-G)<25 and abs(G-B)<25:
                # gray/translucent
                lum = (R+G+B)/3
                ch = 'w' if lum>180 else ('g' if lum>100 else 'd')
            elif B > R+40 and B > G+20:
                ch = 'B'  # blue
            elif R > B+60 and G < B+60:
                ch = 'r'  # red-ish
            elif G > R+20 and G > B+20:
                ch = 'G'  # green-ish
            elif R > G+30 and G > B+30:
                ch = 'y'  # yellow-ish
            elif abs(R-G)<40 and abs(G-B)<40 and R<80 and G<80:
                ch = 'k'  # black
            else:
                ch = '?'
            line.append(ch)
        out.append(''.join(line))
    print('\n'.join(out))

if __name__ == '__main__':
    ascii_art(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
