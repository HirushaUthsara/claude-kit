"""Draws the README pictures. Edit here, not in the .svg files, then run:  python3 docs/images/build.py

Each picture is written twice (-light, -dark) so GitHub can match the reader's theme. Text stays real text and
nothing is loaded from elsewhere: GitHub shows these as plain images. Stdlib only, all shapes drawn for this repo.
Phones shrink the pictures, so keep text at 20 or more in the 600-wide ones.
"""
import pathlib
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).parent
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
THEMES = {
    "light": dict(card="#ffffff", panel="#f6f8fa", line="#d0d7de", ink="#1f2937", muted="#57606a", faint="#d8dee6",
                  violet="#6d4aff", teal="#0b7a75", blue="#2563eb", red="#c62828", amber="#8a5a00", green="#1a7f37",
                  tint=0.10),
    "dark": dict(card="#151b23", panel="#1c232d", line="#3d444d", ink="#f0f6fc", muted="#a5adb8", faint="#39424e",
                 violet="#a690ff", teal="#3fc9bf", blue="#79a8ff", red="#ff8a80", amber="#f0b429", green="#56d364",
                 tint=0.18),
}


def text(x, y, s, size, fill, weight=400, anchor="start", mono=False, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{MONO if mono else SANS}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{extra}>{escape(s)}</text>')


def rect(x, y, w, h, fill, r=10, stroke="none", sw=2, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>'


def tinted(x, y, w, h, color, t, r=10):
    return rect(x, y, w, h, color, r, extra=f' fill-opacity="{t["tint"]}"')


def arrow(x1, y1, x2, y2, color, sw=4):
    """Straight arrow, horizontal or vertical."""
    dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
    a, b = 11, 9
    head = f"M{x2 - a * dx - b * dy} {y2 - a * dy - b * dx}L{x2} {y2}L{x2 - a * dx + b * dy} {y2 - a * dy + b * dx}"
    return (f'<path d="M{x1} {y1}L{x2} {y2}{head}" fill="none" stroke="{color}" stroke-width="{sw}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


# Icons are drawn in a 48 x 48 box: c is the accent colour, f a faint one for the unimportant parts.
ICONS = {
    "note": lambda c, f: (f'<rect x="9" y="5" width="30" height="38" rx="5" stroke="{c}"/>'
                          f'<path d="M16 14h16M16 34h16" stroke="{f}"/><path class="mark" d="M16 24h16" stroke="{c}" stroke-width="6"/>'),
    "resume": lambda c, f: (f'<path d="M12 6h16v34l-8-6-8 6z" stroke="{c}"/>'
                            f'<path d="M34 16l8 8-8 8" stroke="{c}"/>'),
    "shield": lambda c, f: (f'<path d="M24 5l16 6v12c0 10-7 17-16 20C15 40 8 33 8 23V11z" stroke="{c}"/>'
                            f'<path class="mark" d="M17 24l5 5 10-11" stroke="{c}"/>'),
    "lens": lambda c, f: (f'<path d="M5 9h20M5 19h9M5 29h9" stroke="{f}"/><circle cx="28" cy="25" r="11" stroke="{c}"/>'
                          f'<path d="M36 33l8 8" stroke="{c}"/>'),
    "steps": lambda c, f: (f'<path d="M5 41h11V30h11V19h11V8h6" stroke="{c}"/>'
                           f'<circle class="mark" cx="10" cy="24" r="4" fill="{c}" stroke="none"/>'),
    "fork": lambda c, f: (f'<path d="M24 30C24 20 8 22 8 9M24 30V9" stroke="{f}"/>'
                          f'<path d="M24 43V30c0-10 14-8 14-20M31 15l7-7 7 7" stroke="{c}"/>'),
}


def icon(name, x, y, size, c, f):
    return (f'<g transform="translate({x} {y}) scale({size / 48})" fill="none" stroke-width="3.5" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name](c, f)}</g>')


def svg(w, h, title, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">\n'
            f"<title>{escape(title)}</title>\n{style}" + "\n".join(body) + "\n</svg>\n")


def hero(t):
    # The three marks take turns pulsing; readers who ask for less motion get a still picture.
    style = ("<style>.mark{animation:pulse 6s ease-in-out infinite}.b .mark{animation-delay:2s}.c .mark{animation-delay:4s}"
             "@keyframes pulse{0%,30%,100%{opacity:1}12%{opacity:.15}}"
             "@media (prefers-reduced-motion:reduce){.mark{animation:none}}</style>\n")
    out = [rect(1, 1, 1198, 438, t["card"], 28, t["line"]),
           text(64, 160, "claude-kit", 112, t["ink"], 800, extra=' letter-spacing="-3"')]
    for i, s in enumerate(["Memory, guardrails", "and learning for your", "coding agent."]):
        out.append(text(68, 240 + i * 56, s, 46, t["muted"]))
    for i, (cls, name, color, label) in enumerate([("a", "note", "violet", "Remembers"), ("b", "shield", "teal", "Asks first"),
                                                   ("c", "steps", "blue", "Teaches")]):
        y = 40 + i * 124
        out += [tinted(712, y, 444, 112, t[color], t, 22),
                f'<g class="{cls}">{icon(name, 742, y + 22, 68, t[color], t["muted"])}</g>',
                text(840, y + 71, label, 44, t["ink"], 650)]
    return svg(1200, 440, "claude-kit: memory, guardrails and learning for your coding agent", out, style)


TILES = {
    "tile-memory": ("note", "violet", ["I explained this", "to it yesterday."], "vault"),
    "tile-handoff": ("resume", "violet", ["Where were we?"], "handoff"),
    "tile-guard": ("shield", "teal", ["It almost ran that", "against prod."], "security guard"),
    "tile-review": ("lens", "teal", ["The PR review is", "full of noise."], "for Azure DevOps"),
    "tile-learn": ("steps", "blue", ["I want to learn this,", "not skim it."], "two learning skills"),
    "tile-strategy": ("fork", "blue", ["I asked for a strategy", "and got a to-do list."], "strategy"),
}


def tile(name):
    ic, color, lines, skill = TILES[name]

    def draw(t):
        out = [rect(1, 1, 398, 130, t["card"], 14, t["line"]), tinted(18, 28, 76, 76, t[color], t, 16),
               icon(ic, 30, 40, 52, t[color], t["muted"])]
        y = 46 if len(lines) == 2 else 60
        for i, s in enumerate(lines):
            out.append(text(112, y + i * 27, s, 20, t["ink"], 650))
        out += [text(112, y + len(lines) * 27 + 4, skill, 17, t[color], 600), arrow(362, 66, 380, 66, t[color], 3)]
        return svg(400, 132, " ".join(lines) + " " + skill, out)
    return draw


# What `vault.py get "<note>"` printed for a made-up 479-token example note: (section, tokens).
OUTLINE = [("Title and summary", 37), ("Overview", 45), ("Environments", 60), ("Checkout timeouts", 104), ("Stock import", 75), ("Release steps", 65),
           ("Search relevance", 52), ("Open questions", 41)]


def vault(t):
    out = [rect(1, 1, 598, 542, t["card"], 16, t["line"]),
           text(28, 42, "One project note", 24, t["ink"], 700), text(572, 42, "about 480 tokens", 20, t["muted"], anchor="end")]
    y = 62
    for name, tok in OUTLINE:
        hot = name == "Checkout timeouts"
        if hot:
            out += [tinted(20, y, 560, 40, t["violet"], t, 8), rect(20, y, 560, 40, "none", 8, t["violet"], 3)]
        out += [text(36, y + 27, name, 20, t["ink"] if hot else t["muted"], 700 if hot else 400),
                rect(262, y + 14, round(tok * 2.1), 12, t["violet"] if hot else t["faint"], 6),
                text(564, y + 27, f"~{tok}", 20, t["ink"] if hot else t["muted"], 700 if hot else 400, "end")]
        y += 44
    out += [arrow(300, 422, 300, 456, t["violet"]),
            tinted(20, 468, 560, 56, t["violet"], t, 10),
            text(300, 503, "The agent reads one section: ~104 tokens", 22, t["ink"], 700, "middle")]
    return svg(600, 544, "The agent reads one 104-token section, not the whole 480-token note", out)


def guard(t):
    rows = [("git push --force", "Blocked", "red", "Rewrites shared history."),
            ("databricks bundle deploy -t prod", "Asks you", "amber", "It changes production."),
            ("databricks bundle validate -t prod", "Runs", "green", "It only reads.")]
    out = []
    for i, (cmd, verdict, color, why) in enumerate(rows):
        y = 2 + i * 124
        c = t[color]
        out += [rect(1, y, 598, 112, t["card"], 14, t["line"]), rect(12, y + 14, 6, 84, c, 3),
                text(30, y + 42, cmd, 20, t["ink"], 600, mono=True),
                tinted(28, y + 60, 126, 38, c, t, 19), text(91, y + 86, verdict, 20, c, 700, "middle"),
                text(172, y + 86, why, 20, t["muted"])]
    return svg(600, 366, "Three commands and what the security guard does with each", out)


def learn(t):
    steps = [("Try it first", "Your try shows what you know."), ("One idea at a time", "Taught from where you are."),
             ("One check", "You answer before it moves on."), ("Less help each time", "Until you do it alone."),
             ("Review later", "It plans what to revisit.")]
    out = [rect(1, 1, 598, 438, t["card"], 16, t["line"])]
    for i, (a, b) in enumerate(steps):
        x, y = 22 + i * 30, 352 - i * 82
        out += [tinted(x, y, 436, 68, t["blue"], t, 12), f'<circle cx="{x + 36}" cy="{y + 34}" r="20" fill="{t["blue"]}"/>',
                text(x + 36, y + 41, str(i + 1), 21, t["card"], 800, "middle"),
                text(x + 70, y + 30, a, 22, t["ink"], 700), text(x + 70, y + 55, b, 20, t["muted"])]
    return svg(600, 440, "Five steps up: try it first, one idea at a time, one check, less help each time, review later", out)


def strategy(t):
    looks = [("A goal", 56, 62, 120), ("Being better", 190, 62, 178), ("A to-do list", 382, 62, 176),
             ("A label", 108, 118, 122), ("Both sides at once", 244, 118, 232)]
    out = [rect(1, 1, 598, 398, t["card"], 16, t["line"]), text(300, 42, "What only looks like a strategy", 22, t["muted"], 600, "middle")]
    for s, x, y, w in looks:
        out += [rect(x, y, w, 44, t["panel"], 22, t["line"]),
                text(x + w // 2, y + 29, s, 20, t["muted"], 500, "middle", extra=' text-decoration="line-through"')]
    out += [arrow(300, 178, 300, 214, t["blue"]), tinted(40, 228, 520, 146, t["blue"], t, 14),
            text(300, 268, "One clear choice", 28, t["ink"], 800, "middle"),
            text(300, 304, "resting on something true you noticed,", 21, t["ink"], 400, "middle"),
            text(300, 332, "with what it costs you", 21, t["ink"], 400, "middle"),
            text(300, 360, "and what would prove it wrong", 21, t["ink"], 400, "middle")]
    return svg(600, 400, "Goals, promises to be better, to-do lists, labels and doing both are crossed out; one clear choice remains", out)


PICTURES = {"hero": hero, "vault": vault, "guard": guard, "learn": learn, "strategy": strategy, **{n: tile(n) for n in TILES}}

if __name__ == "__main__":
    for name, draw in PICTURES.items():
        for theme, colors in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(draw(colors), encoding="utf-8", newline="\n")
    print(f"wrote {len(PICTURES) * len(THEMES)} files")
