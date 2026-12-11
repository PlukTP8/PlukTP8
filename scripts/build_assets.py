"""Build the SVG assets used by README.md.

Outputs
  assets/hero.svg          banner at the top of the profile
  assets/icons/<name>.svg  one tile per tool that skillicons.dev has no icon for

Text in the banner is converted to outlines, so it looks the same on every OS.
Icon tiles copy the skillicons.dev style (256 px tile, rx 60, #242938) so they sit
next to skillicons.dev icons without standing out.

Setup (once):
  pip install fonttools uharfbuzz
  mkdir -p /tmp/profile-src && cd /tmp/profile-src
  npm pack simple-icons devicon @lobehub/icons-static-svg @fontsource/inter @fontsource/jetbrains-mono
  for f in *.tgz; do mkdir -p "${f%.tgz}" && tar -xzf "$f" -C "${f%.tgz}"; done

Run from the repo root:
  python scripts/build_assets.py --src /tmp/profile-src

To change the banner text, edit HERO below and run the script again.
"""

from __future__ import annotations

import argparse
import glob
import io
import os
import re

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# --------------------------------------------------------------------------- palette
BG_TOP = "#0C1424"
BG_BOTTOM = "#090E1A"
PANEL = "#101A2C"
LINE = "#1E2A42"
LINE_STRONG = "#2A3A5A"
TEXT = "#E6ECF5"
MUTED = "#8E9BB2"
DIM = "#5F6D87"
ACCENT = "#5B9BFF"

# --------------------------------------------------------------------------- content
HERO = {
    "kicker": "FULL-STACK DEVELOPER",
    "name": "Thanaphat Phoojamroon",
    "lines": [
        "Web apps, APIs and admin back-offices,",
        "from the first requirement to production.",
    ],
    "meta": [("EXPERIENCE", "3+ years"), ("CORE STACK", "Next.js · NestJS · AWS")],
    "frame_left": "aws · docker · nginx",
    "frame_right": "ci/cd · github actions",
    # (key, small label, main label, column, row)
    "nodes": [
        ("web", "web", "Next.js", 0, 0),
        ("admin", "back-office", "React", 0, 1),
        ("api", "api", "NestJS", 1, 0.5),
        ("data", "data", "MongoDB · SQL", 2, 0),
        ("ai", "ai", "OpenAI · Gemini", 2, 1),
    ],
}

# Some source glyphs carry extra padding inside their viewBox; scale those up a little.
GLYPH_SCALE = {"jira/jira-original": 1.3, "microsoftsqlserver/microsoftsqlserver-original": 1.1}

# Tiles for tools skillicons.dev has no icon for: file name -> (source, icon, fill color or None)
TILES = {
    "sqlserver": ("devicon", "microsoftsqlserver/microsoftsqlserver-original", None),
    "jira": ("devicon", "jira/jira-original", None),
    "clickup": ("simple", "clickup", "#7B68EE"),
    "n8n": ("simple", "n8n", "#EA4B71"),
    "openai": ("lobe", "openai", "#FFFFFF"),
    "gemini": ("lobe", "gemini-color", None),
    "claude-code": ("lobe", "claudecode-color", None),
}


# --------------------------------------------------------------------------- text to outlines
class Font:
    def __init__(self, path: str):
        tt = TTFont(path)
        tt.flavor = None  # woff -> sfnt so HarfBuzz can read it
        buf = io.BytesIO()
        tt.save(buf)
        data = buf.getvalue()
        self.tt = TTFont(io.BytesIO(data))
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.face = hb.Face(data)
        self.hb = hb.Font(self.face)
        self.upem = self.face.upem

    def _shape(self, text: str):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True})
        return buf.glyph_infos, buf.glyph_positions

    def width(self, text: str, size: float, tracking: float = 0) -> float:
        infos, pos = self._shape(text)
        return sum(p.x_advance for p in pos) * size / self.upem + tracking * max(len(infos) - 1, 0)

    def path(self, text: str, size: float, x: float, y: float, tracking: float = 0) -> str:
        s = size / self.upem
        infos, pos = self._shape(text)
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        cursor = x
        for info, p in zip(infos, pos):
            name = self.order[info.codepoint]
            gx = cursor + p.x_offset * s
            gy = y - p.y_offset * s
            self.glyphs[name].draw(TransformPen(pen, (s, 0, 0, -s, gx, gy)))
            cursor += p.x_advance * s + tracking
        return pen.getCommands()


def text(font: Font, s: str, size: float, x: float, y: float, fill: str,
         tracking: float = 0, anchor: str = "start") -> str:
    if anchor == "end":
        x -= font.width(s, size, tracking)
    elif anchor == "middle":
        x -= font.width(s, size, tracking) / 2
    return f'<path fill="{fill}" d="{font.path(s, size, x, y, tracking)}"/>'


# --------------------------------------------------------------------------- hero
def build_hero(fonts: dict[str, Font]) -> str:
    W, H = 1280, 340
    sans4, sans5, sans6 = fonts["inter400"], fonts["inter500"], fonts["inter600"]
    mono4, mono5 = fonts["mono400"], fonts["mono500"]
    out: list[str] = []

    out.append(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-labelledby="t d">
<title id="t">Thanaphat Phoojamroon, Full-stack Developer</title>
<desc id="d">Web apps, APIs and admin back-offices, from the first requirement to production. 3+ years of experience.</desc>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{BG_TOP}"/><stop offset="1" stop-color="{BG_BOTTOM}"/>
  </linearGradient>
  <radialGradient id="glow" cx="1000" cy="60" r="460" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{ACCENT}" stop-opacity=".16"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>
  </radialGradient>
  <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
    <path d="M32 .5H.5V32" stroke="#FFFFFF" stroke-opacity=".045"/>
  </pattern>
  <linearGradient id="fadeGrad" x1="0" y1="0" x2="1" y2="0">
    <stop offset=".35" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="1"/>
  </linearGradient>
  <mask id="fade"><rect width="{W}" height="{H}" fill="url(#fadeGrad)"/></mask>
  <clipPath id="clip"><rect width="{W}" height="{H}" rx="16"/></clipPath>
</defs>
<rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/>
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#fade)"/>
  <rect width="{W}" height="{H}" fill="url(#glow)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="15.5" stroke="{LINE}"/>''')

    # left column
    x0 = 64
    out.append(f'<rect x="{x0}" y="65" width="9" height="9" rx="2" fill="{ACCENT}"/>')
    out.append(text(mono5, HERO["kicker"], 13.5, x0 + 21, 74, ACCENT, tracking=1.9))
    out.append(text(sans6, HERO["name"], 52, x0 - 2, 136, TEXT, tracking=-1.0))
    for i, line in enumerate(HERO["lines"]):
        out.append(text(sans4, line, 21, x0, 180 + i * 30, MUTED, tracking=-0.1))

    col_x = x0
    for i, (key, value) in enumerate(HERO["meta"]):
        if i:
            out.append(f'<path d="M{round(col_x - 20) + .5:g} 244V286" stroke="{LINE_STRONG}"/>')
        out.append(text(mono4, key, 11.5, col_x, 256, DIM, tracking=1.4))
        out.append(text(sans5, value, 17, col_x, 283, TEXT, tracking=-0.1))
        w = max(mono4.width(key, 11.5, 1.4), sans5.width(value, 17, -0.1))
        col_x += w + 40

    # right column: small architecture diagram inside an infrastructure frame
    fx, fy, fw, fh = 728, 46, 512, 248
    out.append(f'<rect x="{fx + .5:g}" y="{fy + .5:g}" width="{fw - 1}" height="{fh - 1}" rx="12" '
               f'fill="{PANEL}" fill-opacity=".55" stroke="{LINE_STRONG}" stroke-dasharray="3 5"/>')
    out.append(text(mono4, HERO["frame_left"], 11.5, fx + 20, fy + 28, DIM, tracking=0.6))
    out.append(text(mono4, HERO["frame_right"], 11.5, fx + fw - 20, fy + 28, DIM, tracking=0.6, anchor="end"))

    nw, nh, gap = 134, 56, 35
    cols = [fx + 20 + i * (nw + gap) for i in range(3)]
    rows = [fy + 54, fy + 150]  # top of row 0 / row 1

    def node_box(col, row):
        x = cols[col]
        y = round(rows[0] + (rows[1] - rows[0]) * row)
        return x, y

    boxes = {}
    for key, small, main, col, row in HERO["nodes"]:
        x, y = node_box(col, row)
        boxes[key] = (x, y)
        active = key == "api"
        out.append(f'<rect x="{x + .5:g}" y="{y + .5:g}" width="{nw - 1}" height="{nh - 1}" rx="8" '
                   f'fill="#0F1929" stroke="{ACCENT if active else LINE_STRONG}" '
                   f'stroke-opacity="{".7" if active else "1"}"/>')
        out.append(f'<circle cx="{x + nw - 14}" cy="{y + 15}" r="3" fill="{ACCENT if active else "#2E3D5C"}"/>')
        out.append(text(mono4, small, 11, x + 14, y + 21, DIM, tracking=0.4))
        size = 15.0
        while sans5.width(main, size) > nw - 26 and size > 11:
            size -= 0.5
        out.append(text(sans5, main, size, x + 14, y + 42, TEXT))

    def link(a, b, color, opacity="1"):
        ax, ay = boxes[a]
        bx, by = boxes[b]
        x1, y1 = ax + nw, ay + nh / 2
        x2, y2 = bx, by + nh / 2
        mx = (x1 + x2) / 2
        r = 8 if y1 != y2 else 0
        sy = 1 if y2 > y1 else -1
        d = (f"M{x1} {y1} H{mx - r} Q{mx} {y1} {mx} {y1 + sy * r} "
             f"V{y2 - sy * r} Q{mx} {y2} {mx + r} {y2} H{x2}")
        return (f'<path d="{d}" stroke="{color}" stroke-opacity="{opacity}" stroke-width="1.5" '
                f'stroke-linecap="round" stroke-linejoin="round"/>'
                f'<circle cx="{x1}" cy="{y1}" r="2.5" fill="{color}"/>'
                f'<circle cx="{x2}" cy="{y2}" r="2.5" fill="{color}"/>')

    out.append(link("admin", "api", LINE_STRONG))
    out.append(link("api", "ai", LINE_STRONG))
    out.append(link("web", "api", ACCENT, ".9"))
    out.append(link("api", "data", ACCENT, ".9"))

    out.append("</svg>")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- icon tiles
def _load_icon(src: str, kind: str, name: str):
    paths = {
        "simple": f"{src}/simple-icons-*/package/icons/{name}.svg",
        "devicon": f"{src}/devicon*/package/icons/{name}.svg",
        "lobe": f"{src}/lobehub-icons-static-svg-*/package/icons/{name}.svg",
    }
    hits = glob.glob(paths[kind])
    if not hits:
        raise FileNotFoundError(paths[kind])
    svg = open(hits[0], encoding="utf-8").read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    body = re.sub(r"^.*?<svg[^>]*>", "", svg, count=1, flags=re.S)
    body = re.sub(r"</svg>\s*$", "", body)
    body = re.sub(r"<title>.*?</title>", "", body, flags=re.S)
    return vb, body


def _scope_ids(body: str, prefix: str) -> str:
    ids = re.findall(r'id="([^"]+)"', body)
    for i in ids:
        body = body.replace(f'id="{i}"', f'id="{prefix}{i}"')
        body = body.replace(f"url(#{i})", f"url(#{prefix}{i})")
        body = body.replace(f'href="#{i}"', f'href="#{prefix}{i}"')
    return body


def build_tile(src: str, kind: str, name: str, color: str | None) -> str:
    """One 48 px tile in the skillicons.dev style."""
    unit, glyph = 256, 156
    vb, body = _load_icon(src, kind, name)
    body = _scope_ids(body, "g-")
    s = glyph * GLYPH_SCALE.get(name, 1) / max(vb[2], vb[3])
    ox = (unit - vb[2] * s) / 2 - vb[0] * s
    oy = (unit - vb[3] * s) / 2 - vb[1] * s
    fill = f' fill="{color}"' if color else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 {unit} {unit}" fill="none">\n'
            f'<rect width="{unit}" height="{unit}" rx="60" fill="#242938"/>\n'
            f'<g transform="translate({ox:.3f} {oy:.3f}) scale({s:.4f})"{fill}>{body}</g>\n</svg>\n')


# --------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="folder with the unpacked npm packages")
    ap.add_argument("--out", default=".", help="repo root")
    a = ap.parse_args()

    def font(pkg: str, file: str) -> Font:
        hits = glob.glob(f"{a.src}/fontsource-{pkg}-*/package/files/{file}")
        if not hits:
            raise FileNotFoundError(file)
        return Font(hits[0])

    fonts = {
        "inter400": font("inter", "inter-latin-400-normal.woff"),
        "inter500": font("inter", "inter-latin-500-normal.woff"),
        "inter600": font("inter", "inter-latin-600-normal.woff"),
        "mono400": font("jetbrains-mono", "jetbrains-mono-latin-400-normal.woff"),
        "mono500": font("jetbrains-mono", "jetbrains-mono-latin-500-normal.woff"),
    }

    os.makedirs(f"{a.out}/assets/icons", exist_ok=True)
    with open(f"{a.out}/assets/hero.svg", "w", encoding="utf-8") as f:
        f.write(build_hero(fonts))
    for file, (kind, name, color) in TILES.items():
        with open(f"{a.out}/assets/icons/{file}.svg", "w", encoding="utf-8") as f:
            f.write(build_tile(a.src, kind, name, color))
    print("wrote assets/hero.svg and", ", ".join(f"assets/icons/{n}.svg" for n in TILES))


if __name__ == "__main__":
    main()
