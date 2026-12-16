"""Draws shelf-dark.svg and shelf-light.svg: books of skills falling onto a shelf.

GitHub shows a README picture without running any JavaScript. So the physics (the same idea
as bookDrop.js in the mentor allocation project) runs here, once, and the movement is saved
into the picture as CSS keyframes.

Run by hand after editing BOOKS:
  pip install fonttools brotli
  python shelf.py
"""
import math
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

NAME = "Mahanth D U"
LINE = "CS student. I build AI tools and full-stack web apps."

# (skill, thickness, height, colour number). Thicker = used more. None = next group.
BOOKS = [
    ("TypeScript", 78, 330, 0), ("Python", 72, 308, 3), ("C++", 50, 262, 7), None,
    ("React", 64, 322, 2), ("Next.js", 54, 290, 6), ("Tailwind", 48, 268, 5),
    ("Node.js", 60, 312, 1), ("Express", 46, 280, 4), ("FastAPI", 52, 300, 3), None,
    ("PyTorch", 60, 316, 1), ("YOLOv8", 50, 284, 0),
]
LEANING = "YOLOv8"                             # the last book tips onto its neighbour
FLAT = [("OpenCV", 190, 50, 2), ("SQLite", 168, 44, 6)]  # lying down, bottom one first
GROUPS = ["Languages", "Web", "AI and data"]

# base, type and spot inks, from BookArt.jsx
INKS = [("#213e97", "#f5e5bc", "#ca482d"), ("#b53b26", "#f4d9ac", "#182f43"),
        ("#1c433b", "#eddbad", "#d57432"), ("#e0b049", "#241c24", "#943727"),
        ("#262533", "#f0d6b3", "#b9493c"), ("#9cb9ba", "#182e3c", "#ab3926"),
        ("#e7d4af", "#252834", "#234999"), ("#672a32", "#f3d8b3", "#df8d40")]
THEMES = {"dark": ("#f0e9dc", "#b9b2a6", ".5"), "light": ("#17171a", "#55524c", ".22")}

W, H, FLOOR, LEFT, GAP = 1000, 566, 506, 36, 24


# ---------- lettering: outlines, so it looks the same on every computer ----------
class Font:
    def __init__(self, path):
        self.font = TTFont(path)
        self.glyphs, self.cmap = self.font.getGlyphSet(), self.font.getBestCmap()
        self.em = self.font["head"].unitsPerEm

    def width(self, s, size, track=0):
        return sum(self.glyphs[self.cmap[ord(c)]].width * size / self.em + track for c in s) - track

    def path(self, s, size, x, y, track=0):
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        k = size / self.em
        for c in s:
            glyph = self.glyphs[self.cmap[ord(c)]]
            glyph.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            x += glyph.width * k + track
        return pen.getCommands()


SERIF, SANS = Font("fonts/newsreader.woff2"), Font("fonts/inter-tight.woff2")


# ---------- physics ----------
GRAVITY, STEP = 3800, 1 / 240
KICK, STIFFNESS, DAMPING, REST_SPEED = 0.012, 520, 8.5, 95
SECONDS = 5.0


def vary(i, salt):
    x = math.sin((i + 1) * 12.9898 + salt * 78.233) * 43758.5453
    return x - math.floor(x)


def simulate(items):
    """Returns, for every book, its position over time: [(t, x, y, angle), ...]."""
    drop = FLOOR + 40
    fall = math.sqrt(2 * drop / GRAVITY)
    for i, b in enumerate(items):
        side = 1 if vary(i, 1) > 0.35 else -1
        start = side * (1.5 if b["flat"] else 4 + 3 * vary(i, 2))
        b.update(wait=0.35 + i * 0.17 + 0.07 * vary(i, 4), y=drop, v=0, tilt=start,
                 spin=-start * 0.75 / fall, landed=None, lean=0, lean_v=0, track=[])
    for n in range(int(SECONDS / STEP) + 1):
        t = n * STEP
        for i, b in enumerate(items):
            if t >= b["wait"]:
                if b["y"] > 0 or b["v"] > 0 or b["landed"] is None:
                    b["v"] -= GRAVITY * STEP
                    b["y"] += b["v"] * STEP
                    if b["y"] <= 0:
                        hit, b["y"] = -b["v"], 0
                        b["v"] = hit * (0.2 + 0.1 * vary(i, 5)) if hit > REST_SPEED else 0
                        b["spin"] = b["spin"] * 0.3 - math.copysign(hit * KICK, b["tilt"])
                        for near in items[max(i - 1, 0):i]:      # knock the book next to it
                            if not near["flat"] and not b["flat"]:
                                near["spin"] -= hit * KICK * 0.4
                        b["landed"] = b["landed"] or t
                if b["landed"]:
                    b["spin"] -= (STIFFNESS * b["tilt"] + DAMPING * b["spin"]) * STEP
                b["tilt"] += b["spin"] * STEP
                if b["landed"]:
                    # Neighbours stop a book tilting far; there is more room on the open side.
                    low, high = (-0.4, 0.4) if b["flat"] else (-0.9, 2.2)
                    if not low < b["tilt"] < high:
                        b["tilt"] = min(max(b["tilt"], low), high)
                        b["spin"] *= -0.3
                if b["limit"] and b["landed"] and t > b["landed"] + 0.45:
                    b["lean_v"] += (14 + 9 * b["lean"]) * STEP      # topples faster as it goes
                    b["lean"] += b["lean_v"] * STEP
                    if b["lean"] >= b["limit"]:
                        b["lean"], b["lean_v"] = b["limit"], -0.22 * b["lean_v"]
            # A tilted book stands on one bottom corner, not on its middle.
            a = b["tilt"] - b["lean"]
            corner = math.copysign(b["w"] / 2, a)
            r = math.radians(a)
            b["track"].append((t, corner - corner * math.cos(r), -b["y"] - corner * math.sin(r), a))


def keyframes(name, track):
    """Keeps only the moments needed to redraw the movement (Douglas-Peucker)."""
    keep = {0, len(track) - 1}
    stack = [(0, len(track) - 1)]
    while stack:
        lo, hi = stack.pop()
        worst, at = 0, None
        (t0, *p), (t1, *q) = track[lo], track[hi]
        for i in range(lo + 1, hi):
            f = (track[i][0] - t0) / (t1 - t0)
            dx, dy, da = (abs(v - a - (b - a) * f) for v, a, b in zip(track[i][1:], p, q))
            error = max(dx / 0.5, dy / 0.7, da / 0.07)
            if error > worst:
                worst, at = error, i
        if worst > 1:
            keep.add(at)
            stack += [(lo, at), (at, hi)]
    body = "".join(
        f"{100 * t / SECONDS:.2f}%{{transform:translate({x:.1f}px,{y:.1f}px) rotate({a:.2f}deg)}}"
        for t, x, y, a in (track[i] for i in sorted(keep)))
    return f"@keyframes {name}{{{body}}}"


# ---------- drawing ----------
def woodcut(i, x, y, w, h, ink):
    """The small landscape from BookArt.jsx, cropped to the spine."""
    base, kind, spot = ink
    sun = 72 + (i * 23) % 56

    def ridge(offset, step):
        pts = []
        for n in range(0, 101, 4):
            phase = n / step + i + offset
            pts.append(f"{n * 2},{offset + 12 * math.sin(phase) + 5 * math.cos(phase * 2.4):.0f}")
        return " ".join(pts) + " 200,160 0,160"

    trees = "".join(
        f'<use href="#tree" transform="translate({40 + n * 15 + (i * 7) % 9} 150) scale({0.36 + 0.22 * vary(n, i):.2f})"/>'
        for n in range(9))
    return (f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="0 0 200 160" '
            f'preserveAspectRatio="xMidYMid slice"><path fill="{kind}" d="M0 0h200v160H0z"/>'
            f'<circle cx="{sun}" cy="50" r="30" fill="{spot}"/><polygon fill="{base}" points="{ridge(78, 11)}"/>'
            f'<polygon fill="{spot}" points="{ridge(95, 14)}"/><polygon fill="#161923" points="{ridge(116, 17)}"/>'
            f'{trees}</svg><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="none" stroke="{kind}"/>')


def upright(i, b):
    """A standing book. Its bottom middle is at 0,0."""
    w, h, ink = b["w"], b["h"], INKS[b["ink"]]
    x, pic = -w / 2, w * 0.76
    pic_h = h * 0.14
    size = min(w * 0.66, (h * 0.58) / SERIF.width(b["name"], 1, -0.02))
    # Sideways lettering, centred between the picture and the bottom rules.
    top, bottom = -h + 13 + pic_h, -30
    length = SERIF.width(b["name"], size, -0.02 * size)
    title = SERIF.path(b["name"], size, -length / 2, size * 0.24, -0.02 * size)
    rules = "".join(f'<path d="M{-pic / 2:.1f} {y}h{pic:.1f}" stroke="{ink[1]}" stroke-width="{s}"/>'
                    for y, s in ((-26, 1.2), (-21, 4), (-16, 1.2)))
    return (f'<rect x="{x}" y="{-h}" width="{w}" height="{h}" rx="2.5" fill="{ink[0]}"/>'
            + woodcut(i, -pic / 2, -h + 12, pic, pic_h, ink)
            + f'<path transform="translate(0 {(top + bottom) / 2:.1f}) rotate(90)" fill="{ink[1]}" d="{title}"/>{rules}'
            + f'<rect x="{x}" y="{-h}" width="{w}" height="{h}" rx="2.5" fill="url(#round)"/>'
            + f'<path d="M{x + 2} {-h + .7}h{w - 4}" stroke="#fff" stroke-opacity=".45" stroke-width="1.4"/>')


def lying(b):
    w, h, ink = b["w"], b["h"], INKS[b["ink"]]
    x, size = -w / 2, h * 0.7
    length = SERIF.width(b["name"], size)
    title = SERIF.path(b["name"], size, -length / 2, -h / 2 + size * 0.24)
    rules = "".join(f'<path d="M{s * (w / 2 - d):.1f} {-h + 5}v{h - 10}" stroke="{ink[1]}" stroke-width="{t}"/>'
                    for s in (-1, 1) for d, t in ((11, 1.2), (16, 4), (21, 1.2)))
    return (f'<rect x="{x}" y="{-h}" width="{w}" height="{h}" rx="2.5" fill="{ink[0]}"/>{rules}'
            f'<path fill="{ink[1]}" d="{title}"/>'
            f'<rect x="{x}" y="{-h}" width="{w}" height="{h}" rx="2.5" fill="url(#flat)"/>')


# The plant, from HangingPlant.jsx: [x, y, angle, size, kind]
BACK = [(-30, 70, 118, 1, "m"), (32, 70, -120, 1, "m"), (-14, 66, 158, .98, "d"), (16, 66, -160, .95, "m"),
        (-36, 76, 92, 1.05, "d"), (38, 76, -94, 1.05, "d"), (0, 66, 183, .85, "m")]
FRONT = [(-40, 72, 74, .95, "m"), (42, 72, -72, .95, "b"), (-20, 62, 126, .8, "b"), (22, 62, -138, .86, "b"),
         (2, 60, 172, .78, "b"), (-27, 66, 30, .7, "m"), (27, 66, -26, .72, "b"), (-42, 76, 22, .98, "b"),
         (44, 78, -24, .9, "m"), (1, 62, 5, .66, "b")]


def plant():
    def leaves(rows):
        return "".join(f'<use href="#leaf-{k}" transform="translate({x} {y}) rotate({a}) scale({s})"/>'
                       for x, y, a, s, k in rows)

    def vine(x, y, links, size, v):
        # Each link hangs from the one above, so the sway grows towards the tip.
        inner = ""
        for n in reversed(range(links)):
            tip = n == links - 1
            angle = 4 if tip else (-1 if (n + v) % 2 else 1) * (40 - 9 * ((n * 5 + v) % 3))
            kind = "mbmd"[(n * 3 + v) % 4]
            inner = (f'<g class="link" style="animation-delay:{-0.5 * n - v:.1f}s">'
                     f'<path class="stem" d="M0 0Q{3 if n % 2 else -3} 11 0 22"/>'
                     f'<g transform="translate(0 22)">{inner}'
                     f'<use href="#leaf-{kind}" transform="rotate({angle}) scale({size - .28 * n / links:.2f})"/></g></g>')
        return f'<g transform="translate({x} {y})">{inner}</g>'

    return (f'<g transform="translate(872 0)"><g class="pot">{leaves(BACK)}'
            '<path d="M0 4Q-22 40 -43 78M0 4Q-3 40 -3 78M0 4Q22 40 43 78" fill="none" stroke="#94815f" stroke-width="2.4"/>'
            '<path fill="#96491f" d="M-45 84H45L33 133Q31 139 24 139H-24Q-31 139 -33 133Z"/>'
            '<path fill="#b76834" fill-opacity=".33" d="M-30 88H-8L-9 135H-19Q-24 135 -25 130Z"/>'
            '<path fill="#40190a" fill-opacity=".44" d="M18 84H45L33 133Q31 139 24 139H8Q18 118 18 84Z"/>'
            '<rect x="-50" y="74" width="100" height="15" rx="3" fill="#a9592b"/>'
            '<path fill="#40190a" fill-opacity=".44" d="M22 74H47Q50 74 50 77V86Q50 89 47 89H20ZM-45 89H45L44 93H-44Z"/>'
            + vine(-55, 82, 5, .86, 0) + vine(7, 78, 4, .62, 1) + vine(55, 82, 6, .86, 2) + leaves(FRONT)
            + '</g><path fill="#7d6b4c" d="M-9 0H9V3Q9 5 7 5H-7Q-9 5 -9 3Z"/><circle cy="7" r="4.5" fill="#7d6b4c"/></g>')


WING = ('<path fill="#221b1c" d="M0 -5C6 -24 24 -39 43 -38C49 -36 47 -20 38 -10C33 -4 27 -2 25 -1C32 2 37 9 35 17C33 27 24 34 16 32C8 29 3 15 0 4Z"/>'
        '<path fill="#e08a2e" d="M4 -8C9 -21 20 -31 30 -33C26 -25 17 -13 5 -5ZM8 -5C19 -13 27 -23 32 -31C38 -30 37 -21 31 -14C25 -7 16 -4 8 -5ZM3 0C11 -2 21 -1 26 4C22 7 12 6 4 3ZM4 6C13 9 23 9 29 8C31 14 28 20 23 22C15 20 8 14 4 6ZM5 11C9 17 14 21 20 24C17 28 13 27 11 24C8 20 6 16 5 11Z"/>'
        '<path fill="none" stroke="#f7ecd2" stroke-width="2.4" stroke-linecap="round" d="M36 -34.5h.01M41 -33h.01M42.5 -27h.01M41 -20.5h.01M37 -14h.01M31.5 -7.5h.01M30 3.5h.01M32.5 10h.01M31 18h.01M26.5 25h.01M20 29h.01"/>')
LEAF = ("M0 2C-5 -5 -17 -4 -19 8C-21 22 -8 36 0 49C8 36 21 22 19 8C17 -4 5 -5 0 2Z",
        "M0 2C-5 -5 -17 -4 -19 8C-20 15 -17 22 -13 29C-15 17 -8 8 0 12C8 8 13 14 13 25C18 18 20 14 19 8C17 -4 5 -5 0 2Z",
        "M0 15C-4 10 -11 13 -10 21C-9 29 -4 36 0 42C3 35 8 29 9 21C9 13 4 11 0 15Z")
LEAF_INKS = {"m": ("#66852d", "#48661f", "#9dba4e"), "b": ("#93b245", "#66852d", "#cbdc8a"),
             "d": ("#50702a", "#385219", "#7c9d3c")}


def butterfly(x, y):
    """Flies in from the left after the books settle, then rests on a book."""
    frames, steps = [], 44
    for n in range(steps + 1):
        f = n / steps
        ease = 1 - (1 - f) ** 1.8
        bob = (1 - f) * (16 * math.sin(n * 0.95) + 22 * math.sin(n * 0.31))
        px = -50 + (x + 50) * ease
        py = 250 + (y - 250) * ease - 95 * math.sin(math.pi * f) + bob
        turn = 62 - 34 * f + (1 - f) * 12 * math.sin(n * 0.6)
        frames.append(f"{100 * f:.1f}%{{transform:translate({px:.1f}px,{py:.1f}px) rotate({turn:.0f}deg)}}")
    side = f'<g class="flap"><g class="breathe">{WING}</g></g>'
    return (f"@keyframes fly{{{''.join(frames)}}}",
            f'<g class="fly"><g transform="scale(.72)">{side}<g transform="scale(-1 1)">{side}</g>'
            '<path d="M-.8 -14C-2 -22 -5 -28 -9 -31M.8 -14C2 -22 5 -28 9 -31" fill="none" stroke="#1d1a1c" stroke-width="1.2"/>'
            '<g fill="#1d1a1c"><ellipse cy="10" rx="1.9" ry="13"/><ellipse cy="-5" rx="2.7" ry="6.5"/><circle cy="-13" r="2.3"/></g></g></g>')


def build():
    items, groups, x, start = [], [], LEFT, LEFT
    for row in BOOKS:
        if row is None:
            groups.append((start, x))
            x += GAP
            start = x
            continue
        name, w, h, ink = row
        limit = 7 if name == LEANING else 0
        x += h * math.sin(math.radians(limit)) if limit else 0
        items.append(dict(name=name, w=w, h=h, ink=ink, cx=x + w / 2, base=FLOOR, flat=False, limit=limit))
        x += w + 1
    middle, base = W - 30 - FLAT[0][1] / 2, FLOOR
    for n, (name, w, h, ink) in enumerate(FLAT):
        items.append(dict(name=name, w=w, h=h, ink=ink, cx=middle - 7 * n, base=base, flat=True, limit=0))
        base -= h
    assert x < middle - FLAT[0][1] / 2, "The books do not fit on the shelf"
    groups.append((start, W - 30))
    simulate(items)

    css, art = [], []
    for i, b in enumerate(items):
        css.append(keyframes(f"b{i}", b["track"]))
        _, dx, dy, a = b["track"][-1]
        look = lying(b) if b["flat"] else upright(i, b)
        art.append(f'<g transform="translate({b["cx"]:.1f} {b["base"]})"><g class="book" '
                   f'style="animation-name:b{i};transform:translate({dx:.1f}px,{dy:.1f}px) rotate({a:.2f}deg)">{look}</g></g>')
    react = next(b for b in items if b["name"] == "React")
    fly_css, fly = butterfly(react["cx"] + 4, react["base"] - react["h"] - 12)
    css.append(fly_css)
    passing = items[-2]["wait"]  # when the flat books brush past the plant

    labels = "".join(
        f'<path fill="#f6e6c4" d="{SANS.path(g, 17, (a + z - SANS.width(g, 17, .3)) / 2, FLOOR + 21.5, .3)}"/>'
        for g, (a, z) in zip(GROUPS, groups))
    skills = ", ".join(b["name"] for b in items)

    for theme, (ink, soft, shadow) in THEMES.items():
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{NAME}. {LINE} Books on a shelf: {skills}.">
<style>
.book{{animation:{SECONDS}s linear both}}
.pot{{animation:brush 4s {passing + .2:.2f}s ease-in-out both}}
.link{{animation:sway 5s ease-in-out infinite alternate}}
.stem{{fill:none;stroke:#64803a;stroke-width:2.6;stroke-linecap:round}}
.fly{{animation:fly 3.2s 3.6s linear both;transform:translate({react["cx"] + 4:.1f}px,{react["base"] - react["h"] - 12:.1f}px) rotate(28deg)}}
.flap{{animation:flap .11s 3.6s ease-in-out 28 alternate backwards}}
.breathe{{animation:breathe 2.6s 7s ease-in-out infinite alternate}}
@keyframes sway{{from{{transform:rotate(-1.3deg)}}to{{transform:rotate(1.3deg)}}}}
@keyframes brush{{0%,100%{{transform:rotate(0)}}12%{{transform:rotate(3.6deg)}}32%{{transform:rotate(-2.4deg)}}52%{{transform:rotate(1.4deg)}}72%{{transform:rotate(-.7deg)}}88%{{transform:rotate(.3deg)}}}}
@keyframes flap{{from{{transform:scaleX(1)}}to{{transform:scaleX(.25)}}}}
@keyframes breathe{{from{{transform:scaleX(1)}}to{{transform:scaleX(.6)}}}}
{"".join(css)}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<linearGradient id="round"><stop stop-color="#17120b" stop-opacity=".42"/><stop offset=".13" stop-color="#17120b" stop-opacity="0"/><stop offset=".28" stop-color="#fff" stop-opacity=".13"/><stop offset=".62" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#160d05" stop-opacity=".36"/></linearGradient>
<linearGradient id="flat" x2="0" y2="1"><stop stop-color="#fff" stop-opacity=".28"/><stop offset=".3" stop-color="#fff" stop-opacity=".04"/><stop offset="1" stop-color="#160d05" stop-opacity=".42"/></linearGradient>
<linearGradient id="wood" x2="0" y2="1"><stop stop-color="#a06a3c"/><stop offset=".12" stop-color="#85522b"/><stop offset="1" stop-color="#6a3f20"/></linearGradient>
<linearGradient id="under" x2="0" y2="1"><stop stop-color="#000" stop-opacity="{shadow}"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>
<path id="tree" fill="#161923" d="M0 -100L-6 -70L-3 -72L-11 -51L-6 -54L-16 -29L-9 -32L-20 -6H20L9 -32L16 -29L6 -54L11 -51L3 -72L6 -70Z"/>
{"".join(f'<g id="leaf-{k}">' + "".join(f'<path fill="{c}" d="{d}"/>' for c, d in zip(LEAF_INKS[k], LEAF)) + '<path d="M0 3C-1 16 1 28 0 43" fill="none" stroke="#3a541a" stroke-opacity=".4"/></g>' for k in LEAF_INKS)}
</defs>
<path fill="{ink}" d="{SERIF.path(NAME, 74, LEFT, 72, -1.8)}"/>
<path fill="{soft}" d="{SANS.path(LINE, 23, LEFT + 2, 112)}"/>
{plant()}
<path fill="url(#under)" d="M{LEFT - 10} {FLOOR + 32}H{W - 18}l-14 22H{LEFT + 4}z"/>
{"".join(art)}
<rect x="8" y="{FLOOR}" width="{W - 16}" height="32" rx="3" fill="url(#wood)"/>
<path d="M30 {FLOOR + 9}q160 -4 330 1t310 -1t300 2M14 {FLOOR + 27}q200 3 400 -1t300 2t270 -1" fill="none" stroke="#3d210e" stroke-opacity=".35"/>
{labels}
{fly}
</svg>
'''
        with open(f"shelf-{theme}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        print(f"shelf-{theme}.svg", len(svg) // 1024, "KB")


if __name__ == "__main__":
    build()
