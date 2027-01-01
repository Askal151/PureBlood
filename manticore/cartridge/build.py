"""Makes the cartridge that comes with the FAMIKLON: draws its pictures, puts ride.s together and writes app/cart.blood.

    python3 build.py [FILE.nes]

Everything in it was made for PureBlood: no part comes from another game.
"""
import base64, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- letters, five dots wide ----

FONT = {
    'A': '01110 10001 10001 11111 10001 10001 10001', 'B': '11110 10001 11110 10001 10001 10001 11110', 'C': '01111 10000 10000 10000 10000 10000 01111',
    'D': '11110 10001 10001 10001 10001 10001 11110', 'E': '11111 10000 11110 10000 10000 10000 11111', 'F': '11111 10000 11110 10000 10000 10000 10000',
    'G': '01111 10000 10000 10011 10001 10001 01111', 'H': '10001 10001 11111 10001 10001 10001 10001', 'I': '11111 00100 00100 00100 00100 00100 11111',
    'J': '00111 00001 00001 00001 00001 10001 01110', 'K': '10001 10010 11100 10010 10001 10001 10001', 'L': '10000 10000 10000 10000 10000 10000 11111',
    'M': '10001 11011 10101 10101 10001 10001 10001', 'N': '10001 11001 10101 10011 10001 10001 10001', 'O': '01110 10001 10001 10001 10001 10001 01110',
    'P': '11110 10001 10001 11110 10000 10000 10000', 'R': '11110 10001 10001 11110 10010 10001 10001', 'S': '01111 10000 01110 00001 00001 00001 11110',
    'T': '11111 00100 00100 00100 00100 00100 00100', 'U': '10001 10001 10001 10001 10001 10001 01110', 'W': '10001 10001 10001 10101 10101 11011 10001',
    'Y': '10001 10001 01010 00100 00100 00100 00100',
    '0': '01110 10011 10101 10101 11001 10001 01110', '1': '00100 01100 00100 00100 00100 00100 01110', '2': '11110 00001 00001 01110 10000 10000 11111',
    '3': '11110 00001 00110 00001 00001 00001 11110', '4': '10010 10010 10010 11111 00010 00010 00010', '5': '11111 10000 11110 00001 00001 00001 11110',
    '6': '01110 10000 11110 10001 10001 10001 01110', '7': '11111 00001 00010 00100 00100 00100 00100', '8': '01110 10001 01110 10001 10001 10001 01110',
    '9': '01110 10001 10001 01111 00001 00001 01110',
}


class Canvas:
    """Dots of four colours. Which four, a grid of 16 by 16 dots says."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.dots = [[0] * w for _ in range(h)]
        self.words = set()
        self.tint = [[0] * (w // 16) for _ in range((h + 15) // 16)]

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h: self.dots[y][x] = c

    def box(self, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w): self.put(i, j, c)

    def paint(self, x, y, w, h, tint):
        for j in range(y // 16, (y + h + 15) // 16):
            for i in range(x // 16, (x + w + 15) // 16): self.tint[j][i] = tint

    def text(self, words, x, y, c, big=1):
        for k, sign in enumerate(words):
            if sign == ' ': continue
            self.words |= {((x + k * 8 * big + i) // 8, (y + j) // 8) for i in range(5 * big) for j in range(7 * big)}
            for j, row in enumerate(FONT[sign].split()):
                for i, on in enumerate(row):
                    if on == '1': self.box(x + (k * 8 + i) * big, y + j * big, big, big, c)


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def sky():
    """The top of the screen, which stands still: an evening with Mount Merapi."""
    c = Canvas(256, 80)
    for y in range(80):
        # From dark blue through purple to orange.
        v = max(0, (y - 14) / 60) * 2
        for x in range(256):
            base = int(v)
            c.put(x, y, min(2, base + (1 if (v - base) * 16 > BAYER[y % 4][x % 4] else 0)))
    for y in range(80):
        for x in range(256):
            if math.hypot(x - 184, y - 54) < 15 and (y < 52 or y % 4 != 0): c.put(x, y, 3)
    for x in range(256):
        d = abs(x - 104)
        top = 26 + (0 if d < 5 else (d - 5) * 0.62 + 9 * (1 - math.exp(-(d - 5) / 9)) - 4 * (1 - math.exp(-(d - 5) / 9)))
        ridge = 70 + 3 * math.sin(x / 19) + 2 * math.sin(x / 7)
        for y in range(80):
            if y >= min(top, ridge): c.put(x, y, 0)
    for k in range(26):
        x, y = 104 + k * 1.5 + 3 * math.sin(k / 3), 24 - k * 0.62
        for j in range(-2, 3):
            for i in range(-3, 4):
                if i * i + j * j < 3 + k / 4 and (int(x) + i + int(y) + j) % 2 == 0: c.put(int(x) + i, int(y) + j, 2 if k < 9 else 1)
    for x, y in [(18, 9), (52, 20), (150, 8), (214, 18), (236, 34), (34, 36)]: c.put(x, y, 3)
    return c


def street():
    """What goes by, two screens wide. It comes round again."""
    c = Canvas(512, 160)
    c.paint(0, 0, 512, 160, 3)
    # Far roofs with a few lights.
    for x in range(512):
        for y in range(56 + (x // 16 * 7) % 16, 112): c.put(x, y, 0)
    def windows(x, y, nx, ny, lit, dark, step=16):
        for j in range(ny):
            for i in range(nx):
                c.box(x + i * step, y + j * 16, 8, 10, dark)
                c.box(x + 1 + i * step, y + 1 + j * 16, 6, 8, lit if (i * 3 + j * 5) % 4 else dark)
                c.box(x + 4 + i * step, y + 1 + j * 16, 1, 8, dark)
    # A shop for tapes.
    c.paint(0, 32, 96, 80, 1)
    c.box(0, 32, 96, 80, 2)
    c.box(0, 32, 96, 3, 3)
    c.box(0, 35, 96, 1, 1)
    windows(4, 40, 6, 1, 3, 1)
    c.box(0, 56, 96, 16, 1)
    c.text('KASET', 12, 57, 3, 2)
    for x in range(0, 96, 8): c.box(x, 74, 4, 6, 3); c.box(x + 4, 74, 4, 6, 1)
    c.box(8, 82, 40, 30, 1)
    for y in range(84, 112, 4): c.box(9, y, 38, 2, 2)
    c.box(56, 82, 32, 22, 1)
    for j in range(2):
        for i in range(3): c.box(58 + i * 10, 84 + j * 10, 8, 7, 3); c.box(60 + i * 10, 86 + j * 10, 4, 2, 1)
    # A tree between the houses.
    def tree(x):
        c.paint(x, 32, 32, 80, 2)
        c.box(x, 32, 32, 80, 0)
        c.box(x + 13, 76, 6, 36, 1)
        for y in range(32, 84):
            for i in range(32):
                d = min(math.hypot(i - 16, (y - 48) * 1.1), math.hypot(i - 9, (y - 62) * 1.2) + 3, math.hypot(i - 23, (y - 64) * 1.2) + 3)
                if d < 14: c.put(x + i, y, 2 if BAYER[y % 4][i % 4] > d else 1)
    tree(96)
    # A rehearsal studio of bare concrete.
    c.box(128, 16, 80, 96, 1)
    c.box(128, 16, 80, 2, 3)
    c.box(128, 18, 80, 2, 2)
    windows(132, 26, 5, 2, 3, 0)
    c.box(128, 64, 80, 16, 0)
    c.text('STUDIO', 133, 68, 3)
    c.text('24', 189, 68, 2)
    c.box(136, 86, 24, 26, 0)
    c.box(138, 88, 20, 24, 2)
    c.box(154, 99, 2, 3, 0)
    c.box(168, 88, 34, 16, 0)
    for i in range(4): c.box(170 + i * 8, 98 - (i * 5) % 8, 5, 5 + (i * 5) % 8, 2)
    # The Tugu, white and gold, in the middle of its crossing.
    c.paint(224, 0, 48, 112, 1)
    c.box(224, 0, 48, 112, 0)
    for y in range(4, 112):
        half = 1 if y < 10 else 2 if y < 16 else 4 if y < 20 else 3 + (y - 20) // 12 if y < 66 else 10 if y < 70 else 9 if y < 88 else 13 if y < 92 else 12 if y < 104 else 20 if y < 108 else 23
        c.box(248 - half, y, half * 2, 1, 3)
        c.box(248 + half // 3, y, half - half // 3, 1, 2 if y % 2 and y > 20 else 3)
        if y < 20 or y in (66, 67, 88, 89, 104, 108): c.box(248 - half, y, half * 2, 1, 2)
    for y in (26, 38, 50): c.box(246, y, 4, 4, 2)
    c.box(243, 74, 10, 9, 1)
    c.box(244, 75, 8, 7, 2)
    c.box(242, 94, 12, 8, 1)
    tree(272)
    # Food under a striped cloth.
    c.paint(304, 48, 80, 64, 2)
    c.box(304, 48, 80, 64, 0)
    for x in range(304, 384):
        for y in range(52 + abs(x - 344) // 8, 68): c.put(x, y, 3 if (x // 8) % 2 else 2)
    c.box(304, 68, 80, 2, 1)
    c.text('WARUNG', 316, 76, 3)
    c.box(308, 88, 72, 4, 2)
    c.box(310, 92, 68, 20, 1)
    for i in range(7): c.box(314 + i * 9, 84, 5, 4, 3 if i % 2 else 2)
    c.box(305, 60, 2, 52, 1)
    c.box(381, 60, 2, 52, 1)
    # A wall that somebody has written on.
    c.box(384, 64, 96, 48, 1)
    c.box(384, 62, 96, 3, 2)
    for y in range(72, 112, 8):
        for x in range(384 + (y // 8 % 2) * 8, 480, 16): c.box(x, y, 1, 7, 0)
        c.box(384, y, 96, 1, 0)
    c.box(390, 72, 66, 32, 1)
    c.text('PUNK', 392, 74, 3, 2)
    c.text('IS DAD', 400, 94, 3)
    c.box(462, 74, 14, 20, 3)
    c.box(464, 77, 10, 8, 0)
    c.box(464, 88, 10, 1, 1)
    c.box(464, 90, 7, 1, 1)
    tree(480)
    # Wires of the street's poles.
    for x in range(512):
        for k in (0, 5):
            y = 6 + k + round(5 * (1 - ((x % 128 - 64) / 64) ** 2))
            if not 224 <= x < 272 and y < 16 and c.dots[y][x] == 0: c.put(x, y, 1)
    # The pavement and the road.
    c.paint(0, 112, 512, 48, 3)
    c.box(0, 112, 512, 48, 1)
    c.box(0, 112, 512, 2, 3)
    c.box(0, 114, 512, 6, 2)
    for x in range(0, 512, 16): c.box(x, 114, 1, 6, 1)
    c.box(0, 120, 512, 2, 0)
    for x in range(0, 512, 32): c.box(x + 4, 138, 16, 3, 3)
    c.box(0, 156, 512, 4, 2)
    for x in range(0, 512, 8):
        c.put(x + (x // 8 * 5) % 8, 128, 2)
        c.put(x + 3, 150, 0)
    return c


def drawing(rows):
    """A sprite from signs: a space lets the background through."""
    return [[' .xo'.index(s) for s in row.ljust(max(map(len, rows)))] for row in rows]


# The rider, with an amplifier on the back. 32 by 32.
RIDER = [
    '',
    '              xxxxx',
    '             xxxxxxx',
    '            xxxxx...',
    '            xxxxo.o.',
    '            .xxxoooo',
    '             ..ooo.',
    '  ..........  .....',
    ' .xxxxxxxxxx...xxxx.',
    ' .x........x.xxxxxxx.',
    ' .x.oo..oo.x.xxxxxxx..',
    ' .x.oo..oo.x.xxx..xxoo.  ..',
    ' .x........x.xxxx.ooooo...o.',
    ' .x..oooo..x.xxxxx....o.....',
    ' .x.oo..oo.x..xxxx.     .x.',
    ' .x.o....o.x.........   .x.',
    ' .x.oo..oo.x.oooo....  .xx.',
    ' .x..oooo..x..ooooo... .xx.',
    ' .x........x...oooo..xxxxx..',
    ' .xxxxxxxxxx....ooo..xxxxxx..',
    '  ............x.ooo.xxxxxxxx..',
    ' .xxxxxxxxxxxxx.oo.xxxxx....x.',
    ' .xxxxxxxxxxxxx.ooo.xxx......x',
    ' .xx......xxxxx.....xx..oooo.',
    '  ...oooo...xxxxxxxxx..o....o.',
    '  ..o....o.. .........o..oo..o',
    '   .o.oo.o.          .o.oooo.o',
    '  .o..oo..o.         .o.oooo.o',
    '   .o....o.           .o....o.',
    '   ..oooo..            .oooo.',
    '     ....               ....',
    '',
]

TAPE = [
    '', '', '................', '.oooooooooooooo.', '.oxxxxxxxxxxxxo.', '.oxxxxxxxxxxxxo.', '.oo..oooooo..oo.', '.oo.o.oooo.o.oo.', '.oo..oooooo..oo.', '.oooooooooooooo.', '.ooo........ooo.',
    '.oo..........oo.', '................', '', '', '',
]
CHICKEN = [
    '          xx', '         xxx', '         ooo.', '        oo.ox', ' o      oooxx', ' oo    oooo x', ' ooo  ooooo', ' ooooooooooo', ' oooo..ooooo', '  ooo...oooo', '  oooo..ooo', '   oooooooo', '    oooooo',
    '     x  x', '     x  x', '    xx xx',
]


def flip_wheels(rows):
    out = list(rows)
    out[25] = '  ..oo..oo..  .......o.o..o.o'
    out[26] = '   .o....o.          .oo....oo'
    out[27] = '  .oo....oo.         .oo....oo'
    out[28] = '   .oo..oo.           .oo..oo.'
    return out


def tiles_of(dots, w, h):
    """Pieces of 8 by 8, row by row, as the chip wants them."""
    out = []
    for ty in range(h // 8):
        for tx in range(w // 8):
            low, high = bytearray(8), bytearray(8)
            for y in range(8):
                for x in range(8):
                    c = dots[ty * 8 + y][tx * 8 + x] if ty * 8 + y < len(dots) and tx * 8 + x < len(dots[ty * 8 + y]) else 0
                    low[y] |= (c & 1) << (7 - x)
                    high[y] |= (c >> 1) << (7 - x)
            out.append(bytes(low + high))
    return out


def pictures():
    """Both tables of pictures, and the maps that use them."""
    found = [bytes(16)]
    def number(tile):
        if tile not in found: found.append(tile)
        return found.index(tile)
    letters = {}
    for sign in '0123456789SCOREKABLPNIUGHTDYW':
        c = Canvas(16, 16)
        c.box(0, 0, 8, 8, 0)
        c.text(sign, 1, 0, 3)
        letters[sign] = number(tiles_of(c.dots, 8, 8)[0])
    a, b = sky(), street()
    top = [number(t) for t in tiles_of(a.dots, 256, 80)]
    rows = [number(t) for t in tiles_of(b.dots, 512, 160)]
    used = len(found)
    if used > 256:
        # Pieces give way to the ones that look most like them, as long as long as few places use them. All letters stay.
        count = [0] * used
        words = {rows[y * 64 + x] for x, y in b.words}
        for t in top + rows: count[t] += 1
        far = [[sum(bin(x ^ y).count('1') for x, y in zip(a, b)) for b in found] for a in found]
        alive, place = list(range(used)), list(range(used))
        while len(alive) > 256:
            cost, i, j = min((count[i] * far[i][j], i, j) for i in alive if i > len(letters) and i not in words for j in alive if i != j)
            alive.remove(i)
            count[j] += count[i]
            place = [j if k == i else k for k in place]
        place = [alive.index(k) for k in place]
        top, rows = [place[t] for t in top], [place[t] for t in rows]
        letters = {s: place[i] for s, i in letters.items()}
        found = [found[i] for i in alive]
    print('background pieces:', used)
    columns = [[rows[y * 64 + x] for y in range(20)] for x in range(64)]
    # The colours of the squares: each byte has four of them.
    colors = []
    for page in range(2):
        grid = [[a.tint[y][x] if y < 5 else b.tint[y - 5][page * 16 + x] for x in range(16)] for y in range(15)] + [[3] * 16]
        colors.append([grid[y][x] | grid[y][x + 1] << 2 | grid[y + 1][x] << 4 | grid[y + 1][x + 1] << 6 for y in range(0, 16, 2) for x in range(0, 16, 2)])
    ghosts = [bytes(16)]
    # Only the top of it is there, because all of it has to lie behind something.
    block = [[3 if y < 2 else 0] * 8 for y in range(8)]
    ghosts += tiles_of(block, 8, 8)
    place = {}
    for name, rows_, size in [('RIDER', RIDER, 32), ('RIDER2', flip_wheels(RIDER), 32), ('TAPE', TAPE, 16), ('CHICKEN', CHICKEN, 16)]:
        place[name] = len(ghosts)
        ghosts += tiles_of(drawing(rows_), size, size)
    chr_ = b''.join(found).ljust(4096, b'\0') + b''.join(ghosts).ljust(4096, b'\0')
    return chr_, top, columns, colors, letters, place


# ---- music: a scale like the five tones of a pelog, played fast ----

STEPS = 'C C# D D# E F F# G G# A A# B'.split()


def note(name):
    """Two numbers in the program are free: 0 goes on, and 1 is silence."""
    return 0 if name == '.' else 1 if name == '-' else STEPS.index(name[:-1]) + int(name[-1]) * 12 - 24 + 2


LEAD = '''
E5 . . E5 F5 . E5 . C5 . B4 . G4 . . .   B4 . . B4 C5 . B4 . G4 . F4 . E4 . . -
E5 . . E5 F5 . G5 . B5 . G5 . F5 . E5 .   C5 . B4 . G4 . B4 . C5 . . . B4 . . -
E5 . . E5 F5 . E5 . C5 . B4 . G4 . . .   B4 . . B4 C5 . B4 . G4 . F4 . E4 . . -
G5 . F5 . E5 . C5 . F5 . E5 . C5 . B4 .   E4 . E4 F4 . G4 . B4 E5 . . . . . - -
'''.split()
BASS = '''
E2 . E2 . E2 . E2 E3 E2 . E2 . E2 . G2 .   E2 . E2 . E2 . E2 E3 C2 . C2 . B1 . B1 .
E2 . E2 . E2 . E2 E3 G2 . G2 . F2 . F2 .   C2 . C2 . C2 . C2 C3 B1 . B1 . B1 . B1 .
E2 . E2 . E2 . E2 E3 E2 . E2 . E2 . G2 .   E2 . E2 . E2 . E2 E3 C2 . C2 . B1 . B1 .
G2 . G2 . F2 . F2 . C2 . C2 . B1 . B1 .   E2 E2 E2 E2 F2 F2 G2 G2 E2 . . . E2 . - -
'''.split()
# k is the recorded drum, s the loud noise, h the quiet one.
DRUMS = ('k.h.s.h.k.hks.h.' * 7 + 'k.h.s.h.kksssss.').replace(' ', '')
CHORDS = [('E3', 'B3', 'E4', 'G4'), ('E3', 'B3', 'E4', 'F4'), ('E3', 'B3', 'E4', 'G4'), ('C3', 'G3', 'C4', 'E4')] * 2
assert len(LEAD) == len(BASS) == len(DRUMS) == 128, (len(LEAD), len(BASS), len(DRUMS))


def thump():
    """A drum as the chip records sound: one bit for up or down."""
    out, level, bits = bytearray(), 0.0, []
    for i in range(513 * 8):
        t = i / 33144
        want = 26 * math.sin(2 * math.pi * (52 * t + 3.1 * (1 - math.exp(-t * 38)))) * math.exp(-t * 17)
        up = want > level if abs(want - level) > 0.5 else i % 2 == 0
        level += 1 if up else -1
        bits.append(1 if up else 0)
    for i in range(0, len(bits), 8): out.append(sum(b << k for k, b in enumerate(bits[i:i + 8])))
    return bytes(out)


# ---- a small assembler ----

MODES = ['imp', 'acc', 'imm', 'zp', 'zpx', 'zpy', 'abs', 'abx', 'aby', 'ind', 'inx', 'iny', 'rel']
CODES = {}


def define(text, modes):
    for line in text.split(';'):
        name, *codes = line.split()
        CODES[name] = {m: int(c, 16) for m, c in zip(modes, codes) if c != '-'}


define('lda a9 a5 b5 - ad bd b9 a1 b1;adc 69 65 75 - 6d 7d 79 61 71;and 29 25 35 - 2d 3d 39 21 31;cmp c9 c5 d5 - cd dd d9 c1 d1;eor 49 45 55 - 4d 5d 59 41 51;'
       'ora 09 05 15 - 0d 1d 19 01 11;sbc e9 e5 f5 - ed fd f9 e1 f1;sta - 85 95 - 8d 9d 99 81 91;ldx a2 a6 - b6 ae - be - -;ldy a0 a4 b4 - ac bc - - -;'
       'stx - 86 - 96 8e - - - -;sty - 84 94 - 8c - - - -;cpx e0 e4 - - ec - - - -;cpy c0 c4 - - cc - - - -;bit - 24 - - 2c - - - -;'
       'inc - e6 f6 - ee fe - - -;dec - c6 d6 - ce de - - -', ['imm', 'zp', 'zpx', 'zpy', 'abs', 'abx', 'aby', 'inx', 'iny'])
define('asl 0a 06 16 0e 1e;lsr 4a 46 56 4e 5e;rol 2a 26 36 2e 3e;ror 6a 66 76 6e 7e', ['acc', 'zp', 'zpx', 'abs', 'abx'])
define('bcc 90;bcs b0;beq f0;bne d0;bmi 30;bpl 10;bvc 50;bvs 70', ['rel'])
define('clc 18;sec 38;cli 58;sei 78;cld d8;clv b8;dex ca;dey 88;inx e8;iny c8;nop ea;pha 48;pla 68;php 08;plp 28;rti 40;rts 60;tax aa;tay a8;tsx ba;txa 8a;txs 9a;tya 98', ['imp'])
define('jmp 4c 6c;jsr 20 -', ['abs', 'ind'])
SHAPES = [(r'#(.+)', 'imm'), (r'\((.+),x\)', 'inx'), (r'\((.+)\),y', 'iny'), (r'\((.+)\)', 'ind'), (r'(.+),x', 'x'), (r'(.+),y', 'y'), (r'(.+)', '')]


def assemble(text, names, origin):
    """Two rounds: the first one finds the places, and the second one writes."""
    names = dict(names)
    lines = [re.sub(r';.*', '', line).strip() for line in text.split('\n')]
    def value(words):
        words = re.sub(r'\$([0-9a-f]+)', r'0x\1', words)
        words = re.sub(r'%([01]+)', r'0b\1', words)
        if words[0] == '<': return value(words[1:]) & 255
        if words[0] == '>': return value(words[1:]) >> 8
        return eval(words, {'__builtins__': {}}, names)
    for final in (False, True):
        out = bytearray()
        for at, line in enumerate(lines):
            if not line: continue
            here = origin + len(out)
            if '=' in line:
                name, words = line.split('=')
                names[name.strip()] = value(words.strip())
                continue
            if line.endswith(':'):
                names[line[:-1]] = here
                continue
            word, _, rest = line.partition(' ')
            rest = rest.strip()
            if word == '.data':
                out += names['DATA_' + rest]
                continue
            if word == '.byte':
                for w in rest.split(','): out.append(value(w.strip()) & 255 if final else 0)
                continue
            table = CODES[word]
            if not rest or rest == 'a':
                out.append(table['imp' if 'imp' in table else 'acc'])
                continue
            for shape, mode in SHAPES:
                found = re.fullmatch(shape, rest)
                if found: break
            try: v = value(found.group(1))
            except NameError:
                if final: raise
                v = 0xffff
            if 'rel' in table:
                by = v - here - 2
                assert not final or -128 <= by < 128, (at + 1, line, by)
                out += bytes([table['rel'], by & 255])
                continue
            if mode in ('x', 'y', ''):
                short = {'x': 'zpx', 'y': 'zpy', '': 'zp'}[mode]
                mode = short if v < 256 and short in table else {'x': 'abx', 'y': 'aby', '': 'abs'}[mode]
            assert mode in table, (at + 1, line)
            out.append(table[mode])
            out += bytes([v & 255]) if mode in ('imm', 'zp', 'zpx', 'zpy', 'inx', 'iny') else bytes([v & 255, v >> 8])
    return bytes(out), names


def main():
    chr_, top, columns, colors, letters, place = pictures()
    names = {name: at for name, at in place.items()}
    names['ZERO'] = letters['0']
    drum = {'.': 0, 'k': 1, 's': 2, 'h': 3}
    periods = [0, 0] + [round(1789772.727 / (16 * 440 * 2 ** ((n + 24 - 57) / 12)) - 1) for n in range(62)]
    def words(text): return bytes(letters[s] if s != ' ' else 0 for s in text)
    flat = [t for column in columns for t in column]
    names.update({
        'DATA_thump': thump(), 'DATA_top': bytes(top), 'DATA_columns': bytes(flat), 'DATA_colors': bytes(colors[0] + colors[1]),
        'DATA_column_low': bytes((x * 20) & 255 for x in range(64)), 'DATA_column_high': bytes((x * 20) >> 8 for x in range(64)),
        'DATA_low': bytes(p & 255 for p in periods), 'DATA_high': bytes(min(p >> 8, 7) for p in periods),
        'DATA_lead': bytes(map(note, LEAD)), 'DATA_bass': bytes(map(note, BASS)), 'DATA_drums': bytes(drum[d] for d in DRUMS),
        'DATA_chords': bytes(note(n) for c in CHORDS for n in c), 'DATA_score': words('SCORE 0000'), 'DATA_secret': words('KABEL PUTUS'),
        'DATA_arc': bytes(round(44 * math.sin(math.pi * i / 39)) for i in range(40)),
    })
    prg, names = assemble(open(os.path.join(HERE, 'ride.s')).read(), names, 0xc000)
    assert len(prg) <= 16378, len(prg)
    print('program:', len(prg), 'bytes')
    ends = b''.join(names[n].to_bytes(2, 'little') for n in ('nmi', 'start', 'irq'))
    file = b'NES\x1a' + bytes([1, 1, 1, 0]) + bytes(8) + prg.ljust(16378, b'\xff') + ends + chr_
    if len(sys.argv) > 1: open(sys.argv[1], 'wb').write(file)
    text = base64.b64encode(file).decode()
    with open(os.path.join(HERE, '..', 'app', 'cart.blood'), 'w') as out:
        out.write('/// The cartridge that comes with the FAMIKLON, as the file of an emulator. Made by `cartridge/build.py`: change it there.\nnamespace manticore\n\n')
        out.write('/// A ride through Yogyakarta with an amplifier on the back.\npub fn cartridge() -> Vec<u8> {\n    let out: buf<u8> = std.buf.new<u8>()\n    let _ = std.enc.base64_decode(std.bytes.of_str(RIDE), .Standard, mut out) catch { std.Malformed { .. } => 0 }\n    out.view_of().to_vec()\n}\n\n')
        out.write(f'priv const RIDE: str = "{text}"\n')


main()
