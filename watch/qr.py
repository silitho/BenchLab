"""A small QR code, for the pairing link of the spectator page (ME-873): byte mode, error correction
level L, versions 1 to 5 (one block), which holds up to 106 bytes."""

# (data codewords, error correction codewords) of versions 1 to 5 at level L
SIZES = ((19, 7), (34, 10), (55, 15), (80, 20), (108, 26))
MASKS = (lambda r, c: (r + c) % 2, lambda r, c: r % 2, lambda r, c: c % 3, lambda r, c: (r + c) % 3,
         lambda r, c: (r // 2 + c // 3) % 2, lambda r, c: r * c % 2 + r * c % 3,
         lambda r, c: (r * c % 2 + r * c % 3) % 2, lambda r, c: ((r + c) % 2 + r * c % 3) % 2)


def _multiply(a, b):
    """In the field of 256 elements with the polynomial x^8+x^4+x^3+x^2+1."""
    out = 0
    for i in range(7, -1, -1):
        out = (out << 1) ^ ((out >> 7) * 0x11D)
        out ^= ((b >> i) & 1) * a
    return out


def correction(data, n):
    """The n Reed-Solomon codewords of the data codewords."""
    divisor, root = [0] * (n - 1) + [1], 1
    for _ in range(n):
        for j in range(n):
            divisor[j] = _multiply(divisor[j], root) ^ (divisor[j + 1] if j + 1 < n else 0)
        root = _multiply(root, 2)
    rest = [0] * n
    for byte in data:
        factor = byte ^ rest.pop(0)
        rest.append(0)
        rest = [r ^ _multiply(d, factor) for r, d in zip(rest, divisor)]
    return rest


def codewords(data):
    """(version, data and correction codewords)"""
    for version, (room, n) in enumerate(SIZES, 1):
        if len(data) <= room - 2:
            break
    else:
        raise ValueError("too long for this QR code")
    bits = "0100" + format(len(data), "08b") + "".join(format(b, "08b") for b in data)
    bits += "0" * min(4, room * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    words = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    words += [(0xEC, 0x11)[i % 2] for i in range(room - len(words))]
    return version, words + correction(words, n)


def _penalty(m):
    size, score = len(m), 0
    lines = ["".join("1" if v else "0" for v in row) for row in m] + \
            ["".join("1" if m[r][c] else "0" for r in range(size)) for c in range(size)]
    for line in lines:
        run = 1
        for a, b in zip(line, line[1:] + "x"):
            if a == b:
                run += 1
            else:
                score += run - 2 if run >= 5 else 0
                run = 1
        score += 40 * sum(line[i:i + 11] in ("10111010000", "00001011101") for i in range(size - 10))
    score += 3 * sum(m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]
                     for r in range(size - 1) for c in range(size - 1))
    dark = sum(map(sum, m)) * 100 / (size * size)
    return score + 10 * int(abs(dark - 50) // 5)


def matrix(text):
    """The modules of the code as rows of booleans, True is dark."""
    version, words = codewords(text.encode("utf-8"))
    size = 17 + 4 * version
    m = [[None] * size for _ in range(size)]  # None: free for data

    for top, left in ((0, 0), (0, size - 7), (size - 7, 0)):  # finder patterns with their white frame
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= top + r < size and 0 <= left + c < size:
                    ring = max(abs(r - 3), abs(c - 3))
                    m[top + r][left + c] = ring not in (2, 4)
    for i in range(8, size - 8):  # timing patterns
        m[6][i] = m[i][6] = i % 2 == 0
    if version > 1:  # one alignment pattern
        for r in range(-2, 3):
            for c in range(-2, 3):
                m[size - 7 + r][size - 7 + c] = max(abs(r), abs(c)) != 1
    first = [(i, 8) for i in range(6)] + [(7, 8), (8, 8), (8, 7)] + [(8, 14 - i) for i in range(9, 15)]
    second = [(8, size - 1 - i) for i in range(8)] + [(size - 15 + i, 8) for i in range(8, 15)]
    for r, c in first + second:
        m[r][c] = False
    m[size - 8][8] = True

    bits = [(w >> i) & 1 for w in words for i in range(7, -1, -1)]
    free, at, upwards, col = [], 0, True, size - 1
    while col > 0:
        if col == 6:  # the timing column is skipped
            col -= 1
        for r in (range(size - 1, -1, -1) if upwards else range(size)):
            for c in (col, col - 1):
                if m[r][c] is None:
                    m[r][c] = bool(bits[at]) if at < len(bits) else False
                    free.append((r, c))
                    at += 1
        upwards, col = not upwards, col - 2

    def masked(mask):
        out = [row[:] for row in m]
        for r, c in free:
            out[r][c] ^= MASKS[mask](r, c) == 0
        value = 0b01 << 3 | mask  # 01: level L
        rest = value
        for _ in range(10):
            rest = (rest << 1) ^ ((rest >> 9) * 0x537)
        value = (value << 10 | rest) ^ 0x5412
        for places in (first, second):
            for i, (r, c) in enumerate(places):
                out[r][c] = bool(value >> i & 1)
        return out

    return min((masked(k) for k in range(8)), key=_penalty)


def svg(text):
    """The code as an SVG picture, black on white with the quiet zone around it."""
    m = matrix(text)
    size = len(m) + 8
    path = "".join("M%d %dh1v1h-1z" % (c + 4, r + 4) for r, row in enumerate(m) for c, v in enumerate(row) if v)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" shape-rendering="crispEdges">'
            '<path fill="#fff" d="M0 0h%dv%dH0z"/><path fill="#000" d="%s"/></svg>') % (size, size, size, size, path)
