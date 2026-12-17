import os
import struct
import zlib
import math

SS = 2
W = 2048
fb = bytearray(W * W * 3)

def setpx(X, Y, c):
    if 0 <= X < W and 0 <= Y < W:
        i = (Y * W + X) * 3
        fb[i] = c[0]
        fb[i + 1] = c[1]
        fb[i + 2] = c[2]

def rect(x0, y0, x1, y1, c):
    sx0 = x0 * SS
    sy0 = y0 * SS
    sx1 = x1 * SS
    sy1 = y1 * SS
    for yy in range(sy0, sy1):
        for xx in range(sx0, sx1):
            setpx(xx, yy, c)

def rrect(x0, y0, x1, y1, r, c):
    sx0 = x0 * SS
    sy0 = y0 * SS
    sx1 = x1 * SS
    sy1 = y1 * SS
    sr = r * SS
    for yy in range(sy0, sy1):
        for xx in range(sx0, sx1):
            dx = 0
            dy = 0
            if xx < sx0 + sr:
                dx = sx0 + sr - xx
            elif xx >= sx1 - sr:
                dx = xx - (sx1 - sr) + 1
            if yy < sy0 + sr:
                dy = sy0 + sr - yy
            elif yy >= sy1 - sr:
                dy = yy - (sy1 - sr) + 1
            if dx * dx + dy * dy <= sr * sr:
                setpx(xx, yy, c)

def ell(cx, cy, rx, ry, c):
    scx = cx * SS
    scy = cy * SS
    srx = rx * SS
    sry = ry * SS
    for yy in range(scy - sry, scy + sry):
        for xx in range(scx - srx, scx + srx):
            dx = (xx - scx) / srx
            dy = (yy - scy) / sry
            if dx * dx + dy * dy <= 1.0:
                setpx(xx, yy, c)

def ello(cx, cy, rx, ry, c, w):
    scx = cx * SS
    scy = cy * SS
    srx = rx * SS
    sry = ry * SS
    sw = w * SS
    inner_rx = srx - sw
    inner_ry = sry - sw
    for yy in range(scy - sry, scy + sry):
        for xx in range(scx - srx, scx + srx):
            dx = (xx - scx) / srx
            dy = (yy - scy) / sry
            d2 = dx * dx + dy * dy
            if d2 <= 1.0:
                if inner_rx > 0 and inner_ry > 0:
                    idxx = (xx - scx) / inner_rx
                    idyy = (yy - scy) / inner_ry
                    id2 = idxx * idxx + idyy * idyy
                    if id2 >= 1.0:
                        setpx(xx, yy, c)
                else:
                    setpx(xx, yy, c)

def poly(pts, c):
    spts = [(x * SS, y * SS) for x, y in pts]
    miny = min(y for _, y in spts)
    maxy = max(y for _, y in spts)
    for yy in range(miny, maxy + 1):
        xints = []
        n = len(spts)
        for i in range(n):
            x1, y1 = spts[i]
            x2, y2 = spts[(i + 1) % n]
            if y1 == y2:
                continue
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                t = (yy - y1) / (y2 - y1)
                xi = x1 + t * (x2 - x1)
                xints.append(xi)
        xints.sort()
        for i in range(0, len(xints), 2):
            if i + 1 < len(xints):
                xstart = int(math.ceil(xints[i]))
                xend = int(math.floor(xints[i + 1]))
                for xx in range(xstart, xend + 1):
                    setpx(xx, yy, c)

def line(x0, y0, x1, y1, c, w):
    sx0 = x0 * SS
    sy0 = y0 * SS
    sx1 = x1 * SS
    sy1 = y1 * SS
    sw = w * SS
    hw = sw / 2.0
    dx = sx1 - sx0
    dy = sy1 - sy0
    length = math.hypot(dx, dy)
    if length == 0:
        for yy in range(sy0 - int(hw), sy0 + int(hw) + 1):
            for xx in range(sx0 - int(hw), sx0 + int(hw) + 1):
                if (xx - sx0) ** 2 + (yy - sy0) ** 2 <= hw * hw:
                    setpx(xx, yy, c)
        return
    minx = min(sx0, sx1) - int(hw) - 1
    maxx = max(sx0, sx1) + int(hw) + 1
    miny = min(sy0, sy1) - int(hw) - 1
    maxy = max(sy0, sy1) + int(hw) + 1
    for yy in range(miny, maxy + 1):
        for xx in range(minx, maxx + 1):
            t = ((xx - sx0) * dx + (yy - sy0) * dy) / (length * length)
            if 0 <= t <= 1:
                projx = sx0 + t * dx
                projy = sy0 + t * dy
                dist2 = (xx - projx) ** 2 + (yy - projy) ** 2
                if dist2 <= hw * hw:
                    setpx(xx, yy, c)

FONT = {
    'A': (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'B': (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    'C': (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    'D': (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    'E': (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    'F': (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    'G': (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01110),
    'H': (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'I': (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b11111),
    'J': (0b01111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    'K': (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    'L': (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    'M': (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    'N': (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    'O': (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'Q': (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    'R': (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    'S': (0b01110, 0b10001, 0b10000, 0b01110, 0b00001, 0b10001, 0b01110),
    'T': (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    'V': (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    'W': (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    'X': (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    'Z': (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    ';': (0b00000, 0b00000, 0b00100, 0b00000, 0b00100, 0b00000, 0b00100),
    "'": (0b00100, 0b00100, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
    '.': (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00100, 0b00100),
    ':': (0b00000, 0b00100, 0b00000, 0b00000, 0b00100, 0b00000, 0b00000),
    '!': (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00100),
    ' ': (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
}

def text(x, y, string, scale, c):
    cx = x
    for ch in string:
        glyph = FONT.get(ch, FONT[' '])
        for row_idx, row_bits in enumerate(glyph):
            for col in range(5):
                if row_bits & (1 << (4 - col)):
                    rx = col
                    ry = row_idx
                    rect(cx + rx * scale, y + ry * scale,
                         cx + (rx + 1) * scale, y + (ry + 1) * scale, c)
        cx += 6 * scale

def scene():
    for y in range(1024):
        t = y / 1023
        rect(0, y, 1024, y + 1, (int(18 + 6 * t), int(32 + 38 * t), int(54 + 30 * t)))
    ell(512, 470, 470, 430, (250, 232, 190))
    rrect(90, 56, 934, 470, 28, (38, 42, 52))
    rrect(126, 92, 898, 434, 16, (190, 240, 245))
    text(150, 120, 'ASDFGHJKL;;;;', 8, (20, 40, 70))
    text(150, 205, 'QQQWWWEEERRR', 8, (20, 40, 70))
    text(150, 290, 'ZXCVBNM;;;;;', 8, (20, 40, 70))
    text(150, 378, 'SENDING TO: BOSS...', 5, (200, 50, 50))
    rect(735, 378, 760, 413, (200, 50, 50))
    poly([(800, 64), (908, 80), (896, 182), (788, 164)], (250, 220, 90))
    text(806, 96, 'DO NOT', 3, (60, 50, 20))
    text(806, 126, 'SIT', 3, (60, 50, 20))
    poly([(110, 650), (914, 650), (994, 985), (30, 985)], (52, 58, 72))
    for ri, y in enumerate([672, 742, 812, 882]):
        for k in range(12):
            x = 52 + ri * 14 + k * 76
            rrect(x, y, x + 66, y + 52, 7, (215, 220, 228))
    rrect(280, 812, 346, 864, 7, (250, 205, 90))
    rrect(356, 812, 422, 864, 7, (250, 205, 90))
    rrect(280, 882, 346, 934, 7, (250, 205, 90))
    rrect(330, 945, 700, 982, 8, (215, 220, 228))
    rrect(796, 812, 952, 864, 7, (250, 205, 90))
    text(826, 826, 'ENTER', 4, (20, 40, 70))
    line(740, 740, 880, 820, (240, 140, 50), 46)
    line(880, 820, 872, 838, (200, 100, 35), 40)
    ell(512, 678, 302, 248, (40, 26, 18))
    ell(512, 672, 294, 240, (245, 150, 55))
    ell(512, 735, 175, 158, (255, 240, 214))
    line(268, 640, 330, 660, (205, 105, 30), 16)
    line(756, 640, 694, 660, (205, 105, 30), 16)
    line(280, 720, 340, 735, (205, 105, 30), 16)
    line(712, 618, 792, 542, (245, 150, 55), 76)
    ell(800, 515, 72, 88, (40, 26, 18))
    ell(800, 512, 64, 80, (250, 170, 80))
    ell(800, 532, 30, 38, (245, 150, 160))
    ell(768, 478, 13, 18, (245, 150, 160))
    ell(800, 468, 13, 18, (245, 150, 160))
    ell(832, 478, 13, 18, (245, 150, 160))
    poly([(338, 308), (382, 148), (484, 248)], (40, 26, 18))
    poly([(686, 308), (642, 148), (540, 248)], (40, 26, 18))
    poly([(352, 292), (390, 178), (462, 246)], (245, 150, 55))
    poly([(672, 292), (634, 178), (562, 246)], (245, 150, 55))
    poly([(378, 272), (398, 205), (438, 244)], (245, 160, 170))
    poly([(646, 272), (626, 205), (586, 244)], (245, 160, 170))
    ell(512, 402, 224, 217, (40, 26, 18))
    ell(512, 398, 216, 209, (245, 150, 55))
    line(462, 232, 462, 272, (205, 105, 30), 14)
    line(512, 222, 512, 264, (205, 105, 30), 14)
    line(562, 232, 562, 272, (205, 105, 30), 14)
    ell(512, 488, 128, 80, (255, 240, 214))
    # eyes
    ell(425,385,56,68,(40,26,18)); ell(600,385,56,68,(40,26,18)); ell(425,385,50,62,(255,255,255)); ell(600,385,50,62,(255,255,255))
    # pupils side-eye up-right
    ell(447,358,23,31,(30,25,35)); ell(622,358,23,31,(30,25,35))
    # highlights
    ell(455,346,8,10,(255,255,255)); ell(630,346,8,10,(255,255,255))
    line(372,296,420,278,(40,26,18),11); line(420,278,472,292,(40,26,18),11); line(552,292,604,278,(40,26,18),11); line(604,278,652,296,(40,26,18),11)
    poly([(491,460),(533,460),(512,487)],(240,110,130)); line(472,512,496,502,(40,26,18),7); line(496,502,520,514,(40,26,18),7); line(520,514,548,504,(40,26,18),7)  # nose; wavy mouth
    # blush; ell(356,472,44,24,(250,175,165)); ell(668,472,44,24,(250,175,165))
    # whiskers white width 6: line(400,478,268,452,(255,255,255),6); line(398,500,262,500,(255,255,255),6); line(404,522,282,548,(255,255,255),6); line(624,478,756,452,(255,255,255),6); line(626,500,762,500,(255,255,255),6); line(620,522,742,548,(255,255,255),6)
    sweat: poly([(748,262),(724,312),(772,312)],(90,180,240)); ell(748,314,24,22,(90,180,240)); text(782,168,'!',9,(215,60,50)); text(830,205,'!',7,(215,60,50))
    line(438,698,378,818,(245,150,55),92); ell(360,858,120,66,(40,26,18)); ell(360,852,112,59,(250,180,95)); line(308,824,308,862,(40,26,18),7); line(360,818,360,860,(40,26,18),7); line(412,824,412,862,(40,26,18),7); ell(282,878,17,12,(245,150,160)); ell(334,888,17,12,(245,150,160)); ell(386,888,17,12,(245,150,160)); ell(438,878,17,12,(245,150,160))
    poly([(392,512),(452,492),(408,556)],(255,255,255)); ell(238,548,190,74,(40,26,18)); ell(238,545,182,67,(255,255,255)); text(82,522,"WASN'T ME.",6,(35,30,40))

def save():
    import os, struct, zlib
    H = 1024 * SS
    W = 1024 * SS
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        y0 = y * SS
        y1 = y0 + SS
        for x in range(1024):
            x0 = x * SS
            x1 = x0 + SS
            r = g = b = 0
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    i = (yy * W + xx) * 3
                    r += fb[i]
                    g += fb[i + 1]
                    b += fb[i + 2]
            n = SS * SS
            raw.append(r // n)
            raw.append(g // n)
            raw.append(b // n)
    compressed = zlib.compress(bytes(raw), 6)
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', compressed) + chunk(b'IEND', b'')
    out = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out, exist_ok=True)
    path = out + os.sep + 'entry.png'
    with open(path, 'wb') as f:
        f.write(png)
    print(f'wrote {path} ({len(png)} bytes)')
    if out != '/output':
        try:
            os.makedirs('/output', exist_ok=True)
            with open('/output/entry.png', 'wb') as f:
                f.write(png)
        except:
            pass

if __name__ == '__main__':
    scene()
    save()