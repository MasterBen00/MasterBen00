"""Draws the profile banner and project cards as SVG, with text as outlines.

GitHub shows README images without web fonts, so every word is turned into a path.
Needs: pip install fonttools brotli uharfbuzz
Run:   python scripts/draw.py <folder holding the @fontsource-variable packages>
"""
import sys
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONTS = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent.parent / "assets"


class Face:
    def __init__(self, file, **axes):
        font = TTFont(FONTS / file)
        axes = {a.axisTag: axes.get(a.axisTag, a.defaultValue) for a in font["fvar"].axes}
        font = instantiateVariableFont(font, axes)
        font.flavor = None
        data = BytesIO()
        font.save(data)
        self.font = TTFont(BytesIO(data.getvalue()))
        self.glyphs = self.font.getGlyphSet()
        self.order = self.font.getGlyphOrder()
        self.units = self.font["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(data.getvalue()))

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    def width(self, text, size, track=0):
        return sum(p.x_advance / self.units * size + track for _, p in self.shape(text)) - track

    def draw(self, text, x, y, size, fill, track=0, anchor="start"):
        if anchor == "end":
            x -= self.width(text, size, track)
        scale = size / self.units
        pen = SVGPathPen(self.glyphs, ntos=lambda n: f"{n:.1f}".rstrip("0").rstrip("."))
        for info, pos in self.shape(text):
            self.glyphs[self.order[info.codepoint]].draw(
                TransformPen(pen, (scale, 0, 0, -scale, x + pos.x_offset * scale, y - pos.y_offset * scale)))
            x += pos.x_advance * scale + track
        return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


display = Face("bricolage-grotesque/files/bricolage-grotesque-latin-standard-normal.woff2", wght=750, opsz=96)
heading = Face("bricolage-grotesque/files/bricolage-grotesque-latin-standard-normal.woff2", wght=680, opsz=24)
body = Face("inter/files/inter-latin-standard-normal.woff2", wght=430, opsz=14)
strong = Face("inter/files/inter-latin-standard-normal.woff2", wght=600, opsz=14)
mono = Face("jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2", wght=500)

THEMES = {
    "dark": dict(bg="#141c23", card="#1c2933", line="#33474f", text="#e8f0ee", soft="#a9bbbb", a1="#9bd8cb", a2="#abc9e5", a3="#afd595", grid="#9bd8cb"),
    "light": dict(bg="#eef1ec", card="#f7f8f4", line="#c3cfc9", text="#223035", soft="#4d6065", a1="#205b54", a2="#405b76", a3="#486838", grid="#205b54"),
}


def svg(w, h, label, inner):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f'{inner}</svg>\n')


def banner(t):
    """One request on its way through a backend: in at the API, out to the services, down to the data."""
    w, h = 1280, 400
    nodes = {"client": (742, 200), "api": (872, 200), "billing": (1022, 96), "stock": (1022, 200), "search": (1022, 304), "db": (1172, 200)}
    curve = lambda a, b: (lambda p, q: f"M{p[0]} {p[1]}C{(p[0]+q[0])/2} {p[1]} {(p[0]+q[0])/2} {q[1]} {q[0]} {q[1]}")(nodes[a], nodes[b])
    routes = [("client", "api"), ("api", "billing"), ("api", "stock"), ("api", "search"), ("billing", "db"), ("stock", "db"), ("search", "db")]
    out = [f'''<defs><pattern id="g" width="32" height="32" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{t['grid']}" opacity=".16"/></pattern>
<linearGradient id="fade"><stop offset=".42" stop-color="#000"/><stop offset=".8" stop-color="#fff"/></linearGradient><mask id="m"><rect width="{w}" height="{h}" fill="url(#fade)"/></mask>
<clipPath id="c"><rect width="{w}" height="{h}" rx="22"/></clipPath></defs>
<style>.r{{fill:none;stroke:{t['line']};stroke-width:2}}
.p{{fill:none;stroke-width:4;stroke-linecap:round;stroke-dasharray:.09 2;stroke-dashoffset:.1;animation:go 6s cubic-bezier(.45,.05,.4,1) infinite}}
.n{{animation:hit 6s ease-out infinite}}
@keyframes go{{0%{{stroke-dashoffset:.1}}16%,100%{{stroke-dashoffset:-1.01}}}}
@keyframes hit{{0%,100%{{opacity:0}}2%{{opacity:.9}}16%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{.p,.n{{animation:none;opacity:0}}}}</style>
<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{t['bg']}"/><rect width="{w}" height="{h}" fill="url(#g)" mask="url(#m)"/>''']
    out += [f'<path class="r" d="{curve(a, b)}"/>' for a, b in routes]
    # Each beat follows one path through: in, to a service, to the data.
    starts = {("client", "api"): [(0, "a1"), (2, "a2"), (4, "a3")],
              ("api", "billing"): [(.75, "a1")], ("billing", "db"): [(1.5, "a1")],
              ("api", "stock"): [(2.75, "a2")], ("stock", "db"): [(3.5, "a2")],
              ("api", "search"): [(4.75, "a3")], ("search", "db"): [(5.5, "a3")]}
    for route, beats in starts.items():
        for delay, colour in beats:
            out.append(f'<path class="p" pathLength="1" stroke="{t[colour]}" style="animation-delay:{delay - 6:g}s" d="{curve(*route)}"/>')
    hits = {"api": [(.75, "a1"), (2.75, "a2"), (4.75, "a3")], "billing": [(1.5, "a1")], "stock": [(3.5, "a2")], "search": [(5.5, "a3")], "db": [(2.25, "a1"), (4.25, "a2"), (6.25, "a3")]}
    names = {"api": "API", "billing": "billing", "stock": "stock", "search": "search", "db": "data"}
    out.append(f'<circle cx="{nodes["client"][0]}" cy="200" r="7" fill="{t["a1"]}"/>')
    for name, label in names.items():
        x, y = nodes[name]
        half = 48 if name in ("billing", "stock", "search") else 40
        box = f'x="{x-half}" y="{y-24}" width="{half*2}" height="48" rx="13"'
        out.append(f'<rect {box} fill="{t["card"]}" stroke="{t["line"]}" stroke-width="2"/>')
        out += [f'<rect class="n" {box} fill="none" stroke="{t[c]}" stroke-width="2.5" style="animation-delay:{d - 6:g}s"/>' for d, c in hits[name]]
        out.append(mono.draw(label, x - mono.width(label, 17) / 2, y + 6, 17, t["text"]))
    out.append(display.draw("Baniamin Shams", 60, 178, 76, t["text"], -2.4))
    out.append(strong.draw("I build and improve Java backends", 63, 232, 27, t["a1"], -.2))
    out.append(strong.draw("for SaaS teams.", 63, 268, 27, t["a1"], -.2))
    out.append(body.draw("Senior software engineer at Cefalo, Dhaka", 63, 316, 20, t["soft"]))
    out.append(f'</g><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="21" fill="none" stroke="{t["line"]}" stroke-width="2"/>')
    return svg(w, h, "Baniamin Shams. I build and improve Java backends for SaaS teams. Senior software engineer at Cefalo, Dhaka.", "".join(out))


line = 'fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
ICONS = {
    "modulyard": ("#3a86ff", "#1559d6", '<g transform="scale(.75)" fill="#fff"><path d="M6.500 15.500h5V25h-5zM20.500 15.500h5V25h-5z"/><path d="M6.500 7h5.200L16 11.600 20.300 7h5.200v6.200h-4L16 18.800l-5.500-5.600h-4z"/></g>'),
    "ledgerline": ("#1f9d74", "#0f6f5a", f'<path {line} d="M4 6h16M4 12h8M4 18h5m5-1 2.500 2.500L21 14"/>'),
    "burnrate": ("#5f9a1d", "#1f8a63", f'<path {line} d="m3 16 5-5 4 3 8-8M15 6h5v5"/>'),
    "java": ("#c2700a", "#7c5cf0", f'<path {line} d="M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5zM16 10h1.500a2.500 2.500 0 0 1 0 5H16M9 3v2M12 3v2"/>'),
    "present": ("#6d5cf0", "#2a8fd8", f'<rect x="2.500" y="6" width="14" height="10" rx="2" {line}/><path {line} d="M7 20h5M19.200 8.600a3.600 3.600 0 0 1 0 4.800M21.600 6.400a7 7 0 0 1 0 9.200"/>'),
    "tools": ("#2d8f82", "#4a78a8", f'<path {line} d="m8 7-5 5 5 5m8-10 5 5-5 5M13.500 5l-3 14"/>'),
}
CARDS = [
    ("modulyard", "Modulyard", ["A business suite you can turn into", "your own app. 27 modules."], "Java 25 / Spring Boot / Vue 3"),
    ("ledgerline", "Ledgerline", ["Subscription billing with a clock", "you can fast-forward."], "TypeScript / Vue / Workers"),
    ("burnrate", "Burnrate", ["See your daily burn and how long", "your money will last."], "TypeScript / Next.js / Flutter"),
    ("java", "Learn Java Visually", ["Watch Java run, step by step,", "from loops to race conditions."], "TypeScript / Vue"),
    ("present", "Present Me", ["Share slides live by link, with polls", "and questions from the room."], "TypeScript / React / Workers"),
    ("tools", "DevTools", ["Everyday developer tools that run", "in your browser."], "TypeScript / Vue"),
]


def card(t, key, title, lines, tech):
    w, h = 412, 172
    top, bottom, icon = ICONS[key]
    out = [f'<defs><linearGradient id="i" x2="1" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>',
           f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="15" fill="{t["card"]}" stroke="{t["line"]}" stroke-width="1.500"/>',
           f'<rect x="22" y="22" width="44" height="44" rx="11" fill="url(#i)"/><g transform="translate(32 32)">{icon}</g>'.replace("translate(32 32)", "translate(32 32)"),
           heading.draw(title, 80, 52, 23, t["text"], -.4),
           f'<path d="m{w-37} 50 11-11m-9 0h9v9" fill="none" stroke="{t["soft"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>']
    out += [body.draw(s, 22, 95 + i * 22, 15.5, t["soft"]) for i, s in enumerate(lines)]
    out.append(mono.draw(tech, 22, 148, 13, t["a1"]))
    return svg(w, h, f"{title}. {' '.join(lines)} Built with {tech.replace(' /', ',')}.", "".join(out))


for theme, t in THEMES.items():
    (OUT / f"banner-{theme}.svg").write_text(banner(t), encoding="utf-8", newline="\n")
    for key, title, lines, tech in CARDS:
        (OUT / f"{key}-{theme}.svg").write_text(card(t, key, title, lines, tech), encoding="utf-8", newline="\n")
