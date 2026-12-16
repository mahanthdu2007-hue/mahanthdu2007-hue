"""Draws dark.svg and light.svg from ascii.txt, the text below, and live public GitHub numbers.

Standard library only. GitHub Actions runs it once a day (.github/workflows/update.yml).
"""
import json
import os
import re
import urllib.request
from html import escape

USER = "mahanthdu2007-hue"

# Edit your details here. None = a section heading.
INFO = [
    ("Role", "CS student"),
    ("Building", "AI tools and full-stack web apps"),
    ("Languages", "TypeScript, Python, C++"),
    ("Frontend", "React, Next.js, Tailwind CSS"),
    ("Backend", "Node.js, Express, FastAPI, SQLite"),
    ("AI / Vision", "YOLOv8, PyTorch, OpenCV"),
    (None, "Projects"),
    ("PRISM Engine", "career decisions, scored"),
    ("Mentor Allocation", "teams matched to faculty"),
    ("AI Traffic Control", "signals that count cars"),
    ("ViralForge AI", "long videos into Shorts"),
    ("Digital IC Trainer", "a logic lab in the browser"),
    (None, "GitHub"),
]

THEMES = {
    "dark": dict(bg="#0d1117", line="#30363d", text="#e6edf3", dim="#6e7681",
                 key="#ffa657", value="#a5d6ff", accent="#7ee787", art="#7ee787", shade="#2f6f3e"),
    "light": dict(bg="#ffffff", line="#d0d7de", text="#1f2328", dim="#8c959f",
                  key="#953800", value="#0a3069", accent="#116329", art="#116329", shade="#8fc79d"),
}
BAR = ["#3178c6", "#e0a526", "#8b949e"]  # top two languages, then the rest

CH = 8.6           # width of one character; textLength forces it in every font
LH = 21            # line height
GAP = 10           # extra space above a section heading
ART_X, INFO_X, TOP = 28, 440, 84
INFO_COLS = 59
WIDTH = int(INFO_X + INFO_COLS * CH + 28)


def get(url):
    headers = {"User-Agent": "profile-card"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode()


def stats():
    """Only public data, so the numbers match what a visitor sees."""
    api = "https://api.github.com"
    repos = json.loads(get(f"{api}/users/{USER}/repos?per_page=100"))
    langs = {}
    for repo in repos:
        if not repo["fork"]:
            for name, size in json.loads(get(repo["languages_url"])).items():
                langs[name] = langs.get(name, 0) + size
    page = get(f"https://github.com/users/{USER}/contributions")
    found = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
    if not found:
        raise SystemExit("Could not read the contribution count; keeping the old card.")
    total = sum(langs.values())
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:2]
    shares = [(name, size / total) for name, size in top]
    shares.append(("Other", 1 - sum(s for _, s in shares)))
    return len(repos), found.group(1), shares


def draw(theme, art, repos, contributions, shares):
    c = THEMES[theme]
    out = []

    def text(x, y, s, cls):
        out.append(f'<text x="{x:.1f}" y="{y}" class="{cls}" textLength="{len(s) * CH:.1f}" '
                   f'lengthAdjust="spacingAndGlyphs">{escape(s)}</text>')

    rows = INFO + [("Public repos", str(repos)), ("Contributions, past year", contributions)]
    height = TOP + (len(rows) + 4) * LH + 22 + 2 * GAP

    # Left: the art, drawn line by line, centred against the right column.
    art_y = TOP + (height - TOP - 22 - len(art) * 15) // 2 + 4
    for i, line in enumerate(art):
        if line:
            out.append(f'<g class="in" style="animation-delay:{i * 0.045:.2f}s">')
            # Dense characters are the bright face, light ones the shadow.
            for run in re.finditer(r"[#*%@]+|[.:\-=+]+", line):
                cls = "art" if run.group()[0] in "#*%@" else "shade"
                text(ART_X + run.start() * CH, art_y + i * 15, run.group(), cls)
            out.append("</g>")

    # Right: the details.
    y, n = TOP, 0

    def row_start():
        nonlocal n
        out.append(f'<g class="in" style="animation-delay:{0.5 + n * 0.08:.2f}s">')
        n += 1

    def heading(label, cls="head"):
        text(INFO_X, y, label, cls)
        x1 = INFO_X + (len(label) + 1) * CH
        out.append(f'<path d="M{x1:.1f} {y - 4.5}H{INFO_X + INFO_COLS * CH:.1f}" class="rule"/>')

    row_start()
    heading("mahanth@github", "user")
    out.append("</g>")
    for key, value in rows:
        y += LH + (GAP if key is None else 0)
        row_start()
        if key is None:
            heading(value)
        else:
            text(INFO_X, y, key, "key")
            dots = INFO_COLS - len(key) - len(value) - 2
            assert dots > 1, f"Too long for the card: {key}"
            text(INFO_X + (len(key) + 1) * CH, y, "." * dots, "dim")
            text(INFO_X + (INFO_COLS - len(value)) * CH, y, value, "value")
        out.append("</g>")

    # Language bar.
    y += LH
    row_start()
    x, full = INFO_X, INFO_COLS * CH
    for (_, share), colour in zip(shares, BAR):
        w = max(share * full, 3)
        out.append(f'<rect x="{x:.1f}" y="{y - 9}" width="{max(w - 2, 2):.1f}" height="8" rx="2" fill="{colour}"/>')
        x += w
    y += LH
    x = INFO_X
    for (name, share), colour in zip(shares, BAR):
        label = f"{name} {share * 100:.1f}%"
        out.append(f'<circle cx="{x + 4:.1f}" cy="{y - 4}" r="4" fill="{colour}"/>')
        text(x + 14, y, label, "text")
        x += 14 + (len(label) + 1) * CH
    out.append("</g>")

    # Prompt with a blinking cursor.
    y += LH + 6
    row_start()
    text(INFO_X, y, "$", "key")
    text(INFO_X + 2 * CH, y, "open to collaborating", "text")
    out.append(f'<rect x="{INFO_X + 24 * CH:.1f}" y="{y - 12}" width="8" height="15" class="cursor"/></g>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" role="img" aria-label="Terminal card for Mahanth D U">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono","Liberation Mono",monospace;font-size:14px;white-space:pre}}
.art{{fill:{c["art"]}}} .shade{{fill:{c["shade"]}}} .text,.title{{fill:{c["text"]}}} .dim{{fill:{c["dim"]}}}
.key{{fill:{c["key"]}}} .value{{fill:{c["value"]}}}
.user,.head{{font-weight:700}} .user{{fill:{c["accent"]}}} .head{{fill:{c["text"]}}}
.rule{{stroke:{c["line"]};fill:none}} .cursor{{fill:{c["accent"]};animation:blink 1.1s steps(1) infinite}}
.in{{animation:in .35s ease-out both}}
@keyframes in{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.in,.cursor{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="10" fill="{c["bg"]}" stroke="{c["line"]}"/>
<path d="M0 40.5H{WIDTH}" class="rule"/>
<circle cx="24" cy="20" r="6" fill="#ff5f57"/><circle cx="44" cy="20" r="6" fill="#febc2e"/><circle cx="64" cy="20" r="6" fill="#28c840"/>
<text x="{WIDTH / 2}" y="25" text-anchor="middle" class="title">mahanth@github: ~</text>
{chr(10).join(out)}
</svg>
'''


if __name__ == "__main__":
    with open("ascii.txt", encoding="utf-8") as f:
        art = f.read().rstrip("\n").split("\n")
    numbers = stats()
    for theme in THEMES:
        with open(f"{theme}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(draw(theme, art, *numbers))
    print(numbers)
