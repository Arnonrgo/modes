# /// script
# requires-python = ">=3.10"
# dependencies = ["python-pptx>=1.0", "pillow>=10", "pypdfium2>=4"]
# ///
"""present - deck.md -> deck.pptx (native speaker notes) + preview.html.

    uv run present.py build <deck-dir>                 render visuals, slides, pptx, contact sheet
    uv run present.py fetch <deck-dir> <name> "<q>"    Wikimedia Commons photo candidates
    uv run present.py import <deck-dir> <old.pptx> [old.pdf]
                                                       an existing deck's slides, pictures and text

The deck.md format is documented in ../templates/deck.md. Slide geometry lives
only in LAYOUTS below: the pptx builder and the HTML preview both read it, so
the preview (and the contact sheet made from it) shows what the pptx holds.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
# Mermaid runtime + hand-drawn config are visualize's; reuse, never copy.
VIS_ASSETS = SKILL_DIR.parent / "visualize" / "templates" / "assets"

W, H = 1600, 900            # preview / screenshot pixels for one slide
SLIDE_W_PT = 960            # 13.333in; 1pt == W/960 px

THEMES = {
    "light": dict(bg="FFFFFF", fg="1D1D1F", muted="6E6E73", accent="1971C2", panel="1971C2",
                  code_bg="1E1E1E", code_fg="D4D4D4", ph_bg="E9ECEF", ph_fg="495057"),
    "dark":  dict(bg="3A3A3C", fg="F5F5F7", muted="A1A1A6", accent="74C0FC", panel="1864AB",
                  code_bg="1E1E1E", code_fg="D4D4D4", ph_bg="545458", ph_fg="E5E5EA"),
}
# `panel` carries white text, so it must stay dark enough for it on both themes
BAND = dict(color="000000", alpha=0.55, fg="FFFFFF")   # caption band over photos

# ---------------------------------------------------------------- layouts
# Boxes are (x, y, w, h) as fractions of the slide. Element kinds:
#   media  - the slide's visual (rendered fence) or image:, fit cover|contain
#   band   - translucent strip behind text over a photo
#   text   - a slide field (text / sub) at a size in pt
#   bullets, code
# `onmedia` marks layouts where text sits on the picture (white text, band).

@dataclass
class El:
    kind: str
    box: tuple
    key: str = ""
    size: float = 0
    align: str = "l"        # l | c | r
    anchor: str = "m"       # t | m | b
    bold: bool = False
    italic: bool = False
    muted: bool = False
    fit: str = "cover"
    inv: bool = False       # white text: the element sits on an accent panel


TITLE = (.05, .035, .90, .10)       # shared by diagram and code, so titles don't jump
BODY = (.05, .15, .90, .79)


def layout(slide: Slide) -> tuple[list[El], bool]:
    """Return (elements, text_on_media) for a slide."""
    L, f = slide.layout, slide.fields
    has_media = bool(slide.visual or f.get("image") or f.get("brief"))
    if L in ("title", "section"):
        big = 54 if L == "title" else 48
        els = ([El("media", (0, 0, 1, 1)), El("band", (0, 0, 1, 1))] if has_media
               else [El("accent", (0, 0, 1, 1))])
        els += [El("text", (.08, .30, .84, .26), "text", big, "c", "b", bold=True),
                El("text", (.08, .58, .84, .12), "sub", 24, "c", "t")]
        return els, True
    if L == "statement":
        return [El("text", (.10, .25, .80, .42), "text", 48, "c", "m", bold=True),
                El("text", (.10, .70, .80, .14), "sub", 24, "c", "t", muted=True)], False
    if L == "quote":
        return [El("text", (.12, .16, .76, .52), "text", 36, "c", "m", italic=True),
                El("text", (.12, .70, .76, .12), "sub", 22, "c", "t", muted=True)], False
    if L == "photo":
        top = f.get("pos") == "top"
        band = (0, 0, 1, .2) if top else (0, .8, 1, .2)
        txt = (.04, .02, .92, .16) if top else (.04, .82, .92, .16)
        els = [El("media", (0, 0, 1, 1))]
        if f.get("text"):
            els += [El("band", band), El("text", txt, "text", 36, "l", "m")]
        return els, True
    if L == "split":
        left = f.get("side", "left") == "left"
        mx, tx = (0, .54) if left else (.5, .04)
        return [El("media", (mx, 0, .5, 1)),
                El("text", (tx, .14, .42, .44), "text", 40, "l", "b", bold=True),
                El("text", (tx, .62, .42, .26), "sub", 22, "l", "t", muted=True),
                El("bullets", (tx, .62, .42, .32), size=22, anchor="t")], False
    if L == "diagram":
        return [El("text", TITLE, "text", 34, "l", "m", bold=True),
                El("media", BODY, fit="contain")], False
    if L == "bullets":
        return [El("accent", (0, 0, .36, 1)),
                El("text", (.04, .08, .29, .84), "text", 36, "l", "m", bold=True, inv=True),
                El("bullets", (.42, .08, .52, .84), size=30)], False
    if L == "code":
        return [El("text", TITLE, "text", 34, "l", "m", bold=True),
                El("code", BODY)], False
    if L == "keep":
        return [El("media", (0, 0, 1, 1), fit="contain")], False
    sys.exit(f"slide {slide.n}: unknown layout '{L}'")


def media_box(slide: Slide) -> tuple | None:
    for e in layout(slide)[0]:
        if e.kind == "media":
            return e.box
    return None


def _under(els: list[El], has_img: bool, x: float, y: float) -> str | None:
    """What a footer at (x, y) sits on: 'img' (needs a backing), 'dark' or None."""
    for e in reversed(els):
        bx, by, bw, bh = e.box
        if bx <= x <= bx + bw and by <= y <= by + bh:
            if e.kind == "band" or (e.kind == "media" and has_img and e.fit == "cover"):
                return "img"
            if e.kind == "accent":
                return "dark"
    return None


def footers(s: Slide, els: list[El], has_img: bool, credit: str) -> list[tuple]:
    """(text, box, align, under) for the source line and the photo credit.

    The credit sits on its photo rather than in the slide corner, so on a split
    slide it can't be mistaken for a caption of the text half."""
    out = []
    if s.fields.get("source"):
        out.append((s.fields["source"], (.012, .945, .6, .05), "l",
                    _under(els, has_img, .02, .97)))
    if credit:
        m = next((e for e in els if e.kind == "media"), None)
        if m and has_img and m.fit == "cover":
            bx, by, bw, bh = m.box
            w = min(.6, bw - .02)
            box = (bx + bw - w - .01, by + bh - .055, w, .05)
        else:
            box = (.39, .945, .6, .05)
        out.append((credit, box, "r", _under(els, has_img, box[0] + box[2] - .01, box[1] + .04)))
    return out


FOOT_PT = 11


def mix(a: str, b: str, t: float) -> str:
    """Hex colour a at opacity t over b - pptx text has no opacity of its own."""
    return "".join(f"{round(int(a[i:i + 2], 16) * t + int(b[i:i + 2], 16) * (1 - t)):02X}"
                   for i in (0, 2, 4))

# ---------------------------------------------------------------- parsing

@dataclass
class Slide:
    n: int
    fields: dict
    notes: str = ""
    visual: tuple | None = None      # (lang, source) for mermaid/svg/html
    code: str | None = None

    @property
    def layout(self) -> str:
        return self.fields.get("layout", "statement")


def _blocks(text: str) -> list[str]:
    """Split on lines that are exactly '---', ignoring those inside fences."""
    out, cur, fence = [], [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        if line.strip() == "---" and not fence:
            out.append("\n".join(cur)); cur = []
        else:
            cur.append(line)
    out.append("\n".join(cur))
    return out


def _header(src: str, where: str) -> dict:
    d, last = {}, None
    for raw in src.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        s = raw.strip()
        if s.startswith("- ") and last:
            if not isinstance(d[last], list):
                d[last] = [] if d[last] == "" else [d[last]]
            d[last].append(s[2:].strip())
            continue
        if ":" not in s:
            sys.exit(f"{where}: cannot parse header line: {raw!r}")
        k, v = s.split(":", 1)
        last = k.strip()
        v = re.sub(r"\s+#\s.*$", "", v)          # trailing `  # comment`
        d[last] = v.strip().replace("\\n", "\n")
    return d


FENCE = re.compile(r"^```(\w*)[^\n]*\n(.*?)^```[ \t]*$", re.S | re.M)


def parse(path: Path) -> tuple[dict, list[Slide]]:
    blocks = _blocks(path.read_text())
    if blocks[0].strip():
        sys.exit(f"{path}: must start with a '---' deck header")
    blocks = blocks[1:]
    meta = _header(blocks[0], "deck header")
    slides = []
    pairs = blocks[2:]                       # blocks[1] = body after deck header (ignored)
    for i in range(0, len(pairs) - 1, 2):
        n = len(slides) + 1
        f = _header(pairs[i], f"slide {n}")
        body = pairs[i + 1]
        s = Slide(n, f)
        for m in FENCE.finditer(body):
            lang, src = m.group(1).lower(), m.group(2)
            if lang in ("mermaid", "svg", "html"):
                if s.visual:
                    sys.exit(f"slide {n}: only one mermaid/svg/html fence per slide")
                s.visual = (lang, src)
            else:
                s.code = src.rstrip("\n")
        s.notes = _plain(FENCE.sub("", body)).strip()
        slides.append(s)
    if len(pairs) % 2:
        sys.exit(f"{path}: unbalanced '---' - each slide is a header block plus a notes block")
    return meta, slides


def _plain(md: str) -> str:
    md = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", md)
    md = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), md)
    md = re.sub(r"(?<!\w)[*_](\S.*?\S|\S)[*_](?!\w)", r"\1", md)
    md = md.replace("`", "")
    return re.sub(r"\n{3,}", "\n\n", md)

# ---------------------------------------------------------------- chrome

def chrome() -> str:
    for c in [os.environ.get("CHROME"),
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              shutil.which("google-chrome"), shutil.which("chromium"),
              shutil.which("chromium-browser")]:
        if c and Path(c).exists():
            return c
    sys.exit("no Chrome/Chromium found; set CHROME=/path/to/chrome")


WORKERS = 3     # more parallel headless Chromes made screenshots hang


def shoot(html_file: Path, png: Path, w: int, h: int, scale: int = 1, dump: bool = False) -> str:
    """Screenshot html_file to png; with dump, also return the page's final DOM.

    Headless Chrome occasionally hangs on a shot that takes ~10s normally, so a
    stuck run is killed and retried rather than failing the whole build."""
    err = ""
    for _ in range(3):
        with tempfile.TemporaryDirectory() as prof:
            cmd = [chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                   "--no-first-run", "--no-default-browser-check", f"--user-data-dir={prof}",
                   "--allow-file-access-from-files", f"--force-device-scale-factor={scale}",
                   f"--window-size={w},{h}", "--virtual-time-budget=15000",
                   f"--screenshot={png}", *(["--dump-dom"] if dump else []), html_file.as_uri()]
            try:
                r = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=45)
            except subprocess.TimeoutExpired:
                err = "timed out after 45s"
                png.unlink(missing_ok=True)
                continue
        if png.exists():
            return r.stdout
        err = r.stderr[-2000:]
    sys.exit(f"chrome failed on {html_file} after 3 tries:\n{err}")

# ---------------------------------------------------------------- visuals

VISUAL_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<style>
html,body{{margin:0;width:{w}px;height:{h}px;background:#fff;overflow:hidden;
  font-family:Figtree,"Avenir Next",-apple-system,"Segoe UI",sans-serif}}
.stage{{width:{w}px;height:{h}px;display:flex;align-items:center;justify-content:center}}
.stage>svg,.stage>.mermaid{{max-width:100%;max-height:100%}}
</style></head><body><div class="stage">{body}</div>
{scripts}
<script>
// Fit the rendered diagram to the stage, but never blow a small one up past
// MAXZ - a 3-node flowchart at full slide width has absurd text.
var MERMAID = !!document.querySelector('.mermaid');
var MAXZ = MERMAID ? 3 : Infinity, PAD = MERMAID ? 0.94 : 1;  // svg/html fill their box
var t = setInterval(function () {{
  var svg = document.querySelector('.mermaid svg') || document.querySelector('.stage>svg');
  if (!svg) return;
  var vb = svg.viewBox && svg.viewBox.baseVal;
  var vw = vb && vb.width || svg.getBBox().width, vh = vb && vb.height || svg.getBBox().height;
  if (!vw || !vh) return;
  clearInterval(t);
  // explicit size: headless Chrome's viewport is shorter than --window-size
  var z = Math.min({w} * PAD / vw, {h} * PAD / vh, MAXZ);
  svg.removeAttribute('style');
  svg.setAttribute('width', vw * z); svg.setAttribute('height', vh * z);
  var label = svg.querySelector('.nodeLabel, .label, text');
  if (label) document.body.dataset.textpx = (parseFloat(getComputedStyle(label).fontSize) * z).toFixed(1);
}}, 50);
</script></body></html>"""

# Slide diagrams are read from the back of the room, not a laptop: a larger
# base font and tighter spacing than visualize's doc defaults.
SLIDE_MERMAID = """<script>(function () {
  var init = mermaid.initialize.bind(mermaid);
  mermaid.initialize = function (c) {
    c.themeVariables = Object.assign({}, c.themeVariables, {fontSize: '20px'});
    c.flowchart = Object.assign({nodeSpacing: 30, rankSpacing: 40}, c.flowchart);
    return init(c);
  };
})();</script>"""
MIN_TEXT_PX = 14    # diagram label height on the 1600px slide, below which it can't be read


def render_visual(s: Slide, out: Path) -> tuple[Path, float | None]:
    """(png, rendered label height in slide px - None when not measurable)."""
    lang, src = s.visual
    box = media_box(s) or (0, 0, 1, 1)
    w, h = round(box[2] * W), round(box[3] * H)
    key = hashlib.sha256(f"{VISUAL_PAGE}|{SLIDE_MERMAID}|{lang}|{w}x{h}|{src}".encode()).hexdigest()[:10]
    png = out / f"visual-{s.n:02d}-{key}.png"
    side = png.with_suffix(".textpx")
    if png.exists():
        return png, float(side.read_text()) if side.exists() else None
    for old in out.glob(f"visual-{s.n:02d}-*"):
        old.unlink()
    if lang == "mermaid":
        body = f'<pre class="mermaid">{html.escape(src)}</pre>'
        scripts = (f'<script src="{(VIS_ASSETS / "mermaid.min.js").as_uri()}"></script>'
                   f'{SLIDE_MERMAID}'
                   f'<script src="{(VIS_ASSETS / "app.js").as_uri()}"></script>')
    else:
        body, scripts = src, ""
    page = out / f"visual-{s.n:02d}.html"
    page.write_text(VISUAL_PAGE.format(body=body, scripts=scripts, w=w, h=h))
    dom = shoot(page, png, w, h, scale=2, dump=lang == "mermaid")
    m = re.search(r'data-textpx="([\d.]+)"', dom)
    if m:
        side.write_text(m.group(1))
    return png, float(m.group(1)) if m else None

# ---------------------------------------------------------------- media resolution

def media_for(s: Slide, deck: Path, visuals: dict) -> tuple[Path | None, str]:
    """(image path or None, credit). None means draw a placeholder."""
    credit = s.fields.get("credit", "")
    if s.n in visuals:
        return visuals[s.n], credit
    img = s.fields.get("image")
    if img:
        p = (deck / img).resolve()
        if p.exists():
            side = p.with_name(p.name + ".credit")
            if not credit and side.exists():
                credit = side.read_text().strip()
            return p, credit
    return None, credit


def placeholder_text(s: Slide) -> str:
    brief = s.fields.get("brief", "image")
    q = s.fields.get("search")
    return f"IMAGE - {brief}" + (f"\nsearch: {q}" if q else "")

# ---------------------------------------------------------------- html preview

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#2b2b2e;font-family:%(font)s}
.slide{position:relative;width:100%%;aspect-ratio:16/9;overflow:hidden;container-type:inline-size;
  background:#%(bg)s;color:#%(fg)s}
.el{position:absolute;display:flex;overflow:hidden;white-space:pre-wrap;line-height:1.15}
.el.l{text-align:left;justify-content:flex-start}.el.c{text-align:center;justify-content:center}
.el.r{text-align:right;justify-content:flex-end}
.el.t{align-items:flex-start}.el.m{align-items:center}.el.b{align-items:flex-end}
.el>div{width:100%%}
.media img{width:100%%;height:100%%}
.band{background:rgba(0,0,0,%(alpha)s)}
.ph{background:#%(ph_bg)s;color:#%(ph_fg)s;justify-content:center;align-items:flex-start;
  text-align:center;padding:2cqw;font-size:1.6cqw;font-style:italic;border:.25cqw dashed #%(ph_fg)s}
.code{background:#%(code_bg)s;color:#%(code_fg)s;font-family:Menlo,Consolas,monospace;
  padding:1.2cqw;align-items:flex-start;border-radius:.5cqw}
ul.bl{margin:0;padding-left:1.2em}ul.bl li{margin:.25em 0}
.backed{background:rgba(0,0,0,%(alpha)s);padding:.2cqw .6cqw;border-radius:.3cqw}
.deck{max-width:1100px;margin:0 auto;padding:24px}
.card{margin:0 0 36px}.num{color:#aaa;font:12px Menlo,monospace;margin:0 0 6px}
.notes{background:#fffbe6;color:#3b3200;padding:12px 16px;font:14px/1.5 -apple-system,sans-serif;
  white-space:pre-wrap;border-radius:0 0 6px 6px}
.shot body,body.shot{background:transparent}.shot .deck{padding:0;max-width:none}
"""


def cq(pt: float) -> str:
    """pt -> container-query width units, so text scales with the slide."""
    return f"{pt / SLIDE_W_PT * 100:.3f}cqw"


def slide_html(s: Slide, meta: dict, deck: Path, visuals: dict, rel: Path) -> str:
    th = THEMES[meta.get("theme", "light")]
    els, on_media = layout(s)
    img, credit = media_for(s, deck, visuals)
    parts = []

    def pos(b):
        return f"left:{b[0]*100}%;top:{b[1]*100}%;width:{b[2]*100}%;height:{b[3]*100}%"

    for e in els:
        st = pos(e.box)
        if e.kind == "media":
            if img:
                fit = "contain" if e.fit == "contain" else "cover"
                src = os.path.relpath(img, rel)
                parts.append(f'<div class="el media" style="{st}"><img src="{html.escape(src)}" '
                             f'style="object-fit:{fit}"></div>')
            else:
                parts.append(f'<div class="el ph" style="{st}"><div>'
                             f'{html.escape(placeholder_text(s))}</div></div>')
        elif e.kind == "band":
            parts.append(f'<div class="el band" style="{st}"></div>')
        elif e.kind == "accent":
            parts.append(f'<div class="el" style="{st};background:#{th["panel"]}"></div>')
        elif e.kind == "text":
            v = s.fields.get(e.key)
            if not v:
                continue
            col = BAND["fg"] if on_media or e.inv else (th["muted"] if e.muted else th["fg"])
            sty = (f"{st};font-size:{cq(e.size)};color:#{col};"
                   f"font-weight:{700 if e.bold else 400};font-style:{'italic' if e.italic else 'normal'}")
            parts.append(f'<div class="el {e.align} {e.anchor}" style="{sty}">'
                         f'<div>{html.escape(v)}</div></div>')
        elif e.kind == "bullets":
            items = s.fields.get("bullets")
            if items:
                items = items if isinstance(items, list) else [items]
                lis = "".join(f"<li>{html.escape(i)}</li>" for i in items)
                parts.append(f'<div class="el l {e.anchor}" style="{st};font-size:{cq(e.size)}">'
                             f'<ul class="bl">{lis}</ul></div>')
        elif e.kind == "code" and s.code:
            sz = code_size(s.code, e.box)
            parts.append(f'<div class="el code" style="{st};font-size:{cq(sz)}">'
                         f'<div>{html.escape(s.code)}</div></div>')
    for text, b, al, under in footers(s, els, img is not None, credit):
        col = BAND["fg"] if under else mix(th["fg"], th["bg"], .7)
        cls = ' class="backed"' if under == "img" else ""
        parts.append(f'<div class="el {al} b" style="{pos(b)};font-size:{cq(FOOT_PT)};color:#{col}">'
                     f'<div><span{cls}>{html.escape(text)}</span></div></div>')
    return f'<div class="slide">{"".join(parts)}</div>'


def page(meta: dict, body: str, shot: bool = False) -> str:
    th = THEMES[meta.get("theme", "light")]
    font = f'"{meta.get("font", "Helvetica Neue")}",Helvetica,Arial,sans-serif'
    css = CSS % dict(th, font=font, alpha=BAND["alpha"])
    cls = ' class="shot"' if shot else ""
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(meta.get("title", ""))}'
            f'</title><style>{css}</style></head><body{cls}><div class="deck">{body}</div></body></html>')


def code_size(code: str, box: tuple) -> float:
    lines = code.splitlines() or [""]
    h_pt, w_pt = box[3] * 540 * .9, box[2] * SLIDE_W_PT * .95
    by_h = h_pt / (len(lines) * 1.25)
    by_w = w_pt / (max(len(l) for l in lines) * .6 or 1)
    return max(9, min(24, by_h, by_w))

# ---------------------------------------------------------------- pptx

def set_theme_fonts(theme_part, font: str) -> None:
    """Deck font lives in the theme, so it can be changed once in Keynote/PowerPoint."""
    xml = theme_part.blob.decode("utf-8")
    xml = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*',
                 lambda m: m.group(1) + html.escape(font, quote=True), xml)
    theme_part._blob = xml.encode("utf-8")


def build_pptx(meta: dict, slides: list[Slide], deck: Path, visuals: dict, out: Path) -> None:
    from PIL import Image
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt

    th = THEMES[meta.get("theme", "light")]
    font = meta.get("font", "Helvetica Neue")
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    SW, SH = prs.slide_width, prs.slide_height
    set_theme_fonts(prs.slide_master.part.part_related_by(RT.THEME), font)
    title_only = prs.slide_layouts[5]
    ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
    ANCH = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}

    def emu(b):
        return [Emu(int(b[0] * SW)), Emu(int(b[1] * SH)), Emu(int(b[2] * SW)), Emu(int(b[3] * SH))]

    def fill(shp, color, alpha=None):
        shp.fill.solid(); shp.fill.fore_color.rgb = RGBColor.from_string(color)
        if alpha is not None:
            clr = shp.fill._xPr.find(qn("a:solidFill"))[0]
            clr.append(clr.makeelement(qn("a:alpha"), {"val": str(int(alpha * 100000))}))

    def rect(sl, b, color, alpha=None, dash=None):
        shp = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, *emu(b))
        fill(shp, color, alpha)
        if dash:
            shp.line.color.rgb = RGBColor.from_string(dash); shp.line.width = Pt(2)
        else:
            shp.line.fill.background()
        shp.shadow.inherit = False
        return shp

    def textbox(sl, b, lines, size, color, align="l", anchor="m", bold=False,
                italic=False, face=None, bullets=False, shape=None):
        tb = shape or sl.shapes.add_textbox(*emu(b))
        if shape is not None:
            tb.left, tb.top, tb.width, tb.height = emu(b)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
        tf.vertical_anchor = ANCH[anchor]
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = ALIGN[align]
            r = p.add_run(); r.text = ("•  " + line) if bullets else line
            f = r.font
            f.size, f.bold, f.italic = Pt(size), bold, italic
            if face:
                f.name = face
            f.color.rgb = RGBColor.from_string(color)
            if bullets:
                p.space_after = Pt(size * .35)
        return tb

    def picture(sl, path, b, fit, alt):
        x, y, w, h = emu(b)
        iw, ih = Image.open(path).size
        if fit == "contain":
            z = min(w / iw, h / ih)
            pw, ph = int(iw * z), int(ih * z)
            pic = sl.shapes.add_picture(str(path), Emu(x + (w - pw) // 2), Emu(y + (h - ph) // 2),
                                        Emu(pw), Emu(ph))
            pic._element.nvPicPr.cNvPr.set("descr", alt)
            return
        pic = sl.shapes.add_picture(str(path), x, y, w, h)
        pic._element.nvPicPr.cNvPr.set("descr", alt)
        ir, br = iw / ih, w / h
        if ir > br:
            c = (1 - br / ir) / 2; pic.crop_left = pic.crop_right = c
        else:
            c = (1 - ir / br) / 2; pic.crop_top = pic.crop_bottom = c

    for s in slides:
        sl = prs.slides.add_slide(title_only)
        title = sl.shapes.title
        sl.background.fill.solid(); sl.background.fill.fore_color.rgb = RGBColor.from_string(th["bg"])
        els, on_media = layout(s)
        img, credit = media_for(s, deck, visuals)
        for e in els:
            if e.kind == "media":
                if img:
                    picture(sl, img, e.box, e.fit, s.fields.get("brief") or s.fields.get("text", ""))
                else:
                    rect(sl, e.box, th["ph_bg"], dash=th["ph_fg"])
                    textbox(sl, e.box, placeholder_text(s).split("\n"), 18, th["ph_fg"], "c", "t", italic=True)
            elif e.kind == "band":
                rect(sl, e.box, BAND["color"], alpha=BAND["alpha"])
            elif e.kind == "accent":
                rect(sl, e.box, th["panel"])
            elif e.kind == "text" and s.fields.get(e.key):
                col = BAND["fg"] if on_media or e.inv else (th["muted"] if e.muted else th["fg"])
                # `text` goes in the real title placeholder so outlines, navigators and
                # screen readers see a slide title
                is_title = e.key == "text" and title is not None
                textbox(sl, e.box, s.fields[e.key].split("\n"), e.size, col, e.align, e.anchor,
                        e.bold, e.italic, shape=title if is_title else None)
                if is_title:
                    # the placeholder comes first in z-order; restack it so a photo or
                    # band drawn earlier in this layout sits beneath it, not on top
                    el = title._element; tree = el.getparent(); tree.remove(el)
                    ext = tree.find(qn("p:extLst"))
                    ext.addprevious(el) if ext is not None else tree.append(el)
                    title = None
            elif e.kind == "bullets" and s.fields.get("bullets"):
                items = s.fields["bullets"]
                items = items if isinstance(items, list) else [items]
                textbox(sl, e.box, items, e.size, th["fg"], "l", e.anchor, bullets=True)
            elif e.kind == "code" and s.code:
                rect(sl, e.box, th["code_bg"])
                pad = (e.box[0] + .01, e.box[1] + .015, e.box[2] - .02, e.box[3] - .03)
                textbox(sl, pad, s.code.split("\n"), code_size(s.code, e.box), th["code_fg"],
                        "l", "t", face="Menlo")
        if title is not None:
            title._element.getparent().remove(title._element)
        for text, b, al, under in footers(s, els, img is not None, credit):
            col = BAND["fg"] if under else mix(th["fg"], th["bg"], .7)
            if under == "img":
                # a backing the width of the text, not of the whole slot
                w = min(b[2], (len(text) * FOOT_PT * .55 + 14) / SLIDE_W_PT)
                b = (b[0] + b[2] - w, b[1], w, b[3]) if al == "r" else (b[0], b[1], w, b[3])
            tb = textbox(sl, b, [text], FOOT_PT, col, al, "m" if under == "img" else "b")
            if under == "img":
                fill(tb, BAND["color"], BAND["alpha"])
        if s.notes:
            sl.notes_slide.notes_text_frame.text = s.notes
    prs.core_properties.title = meta.get("title", "")
    prs.core_properties.author = meta.get("author", "")
    prs.save(out)

# ---------------------------------------------------------------- contact sheet

def contact(pngs: list[Path], out: Path, cols: int = 5, tw: int = 320) -> None:
    from PIL import Image, ImageDraw
    th = round(tw * 9 / 16)
    rows = (len(pngs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + 26) + 8), "#2b2b2e")
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(pngs):
        im = Image.open(p).convert("RGB").resize((tw, th))
        x, y = 8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + 26)
        sheet.paste(im, (x, y + 18))
        d.text((x, y + 2), str(i + 1), fill="#dddddd")
    sheet.save(out)

def old_refs(s: Slide) -> list[int]:
    """Old slide numbers in `from:` - the slides this one replaces or carries."""
    v = s.fields.get("from", "")
    return [int(x) for x in re.findall(r"\d+", " ".join(v) if isinstance(v, list) else v)]


def pairs(slides: list[Slide], old_dir: Path, new_dir: Path, out: Path, tw: int = 480) -> None:
    """Old slide(s) left, their replacement right - for judging whether the update got worse."""
    from PIL import Image, ImageDraw
    th = round(tw * 9 / 16)
    rows = [(s.n, [old_dir / f"{k:02d}.png" for k in old_refs(s)]) for s in slides if old_refs(s)]
    if not rows:
        return
    cols = max(len(o) for _, o in rows) + 1
    sheet = Image.new("RGB", (cols * (tw + 8) + 8, len(rows) * (th + 26) + 8), "#2b2b2e")
    d = ImageDraw.Draw(sheet)
    for r, (n, olds) in enumerate(rows):
        y = 8 + r * (th + 26)
        cells = [(f"old {p.stem}", p) for p in olds] + [(f"new {n}", new_dir / f"{n:02d}.png")]
        for c, (label, p) in enumerate(cells):
            x = 8 + (cols - 1 if c == len(olds) else c) * (tw + 8)   # new always in the last column
            if p.exists():
                sheet.paste(Image.open(p).convert("RGB").resize((tw, th)), (x, y + 18))
            d.text((x, y + 2), label, fill="#ffd43b" if label.startswith("new") else "#dddddd")
    sheet.save(out)

# ---------------------------------------------------------------- lint

def lint(slides: list[Slide]) -> list[str]:
    """Word-budget and completeness warnings; see templates/slides.md for why."""
    warn = []
    exempt = {"quote", "code", "bullets"}
    for s in slides:
        f = s.fields
        words = len(re.findall(r"\w+", f.get("text", "")))
        if s.layout not in exempt and words > 12:
            warn.append(f"slide {s.n}: {words} words on the slide - move them to the notes")
        if isinstance(f.get("bullets"), list) and len(f["bullets"]) > 6:
            warn.append(f"slide {s.n}: {len(f['bullets'])} bullets - split the slide")
        if not s.notes and s.layout != "title":
            warn.append(f"slide {s.n}: no speaker notes")
        if media_box(s) and not (s.visual or f.get("image") or f.get("brief")):
            warn.append(f"slide {s.n}: {s.layout} layout with no visual, image or brief")
        if f.get("image") and not s.visual and not f.get("brief") and s.layout != "keep":
            warn.append(f"slide {s.n}: image without a brief - the placeholder will be empty if it goes missing")
    return warn

# ---------------------------------------------------------------- commands

def cmd_build(a) -> None:
    deck = Path(a.dir).resolve()
    src = deck / "deck.md"
    meta, slides = parse(src)
    if meta.get("theme", "light") not in THEMES:
        sys.exit(f"theme must be one of {list(THEMES)}")
    bdir = deck / "build"; vdir = bdir / "visuals"; sdir = bdir / "slides"
    for d in (vdir, sdir):
        d.mkdir(parents=True, exist_ok=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        futs = {s.n: ex.submit(render_visual, s, vdir) for s in slides if s.visual}
        rendered = {n: f.result() for n, f in futs.items()}
    visuals = {n: png for n, (png, _) in rendered.items()}

    cards = []
    for s in slides:
        cards.append(f'<div class="card"><div class="num">{s.n} · {s.layout}</div>'
                     f'{slide_html(s, meta, deck, visuals, deck)}'
                     f'<div class="notes">{html.escape(s.notes) or "<i>no notes</i>"}</div></div>')
    (deck / "preview.html").write_text(page(meta, "".join(cards)))

    for old in sdir.glob("*"):
        old.unlink()
    jobs = []
    for s in slides:
        p = sdir / f"{s.n:02d}.html"
        p.write_text(page(meta, slide_html(s, meta, deck, visuals, sdir), shot=True))
        jobs.append((p, sdir / f"{s.n:02d}.png"))
    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(lambda j: shoot(j[0], j[1], W, H), jobs))
    contact([j[1] for j in jobs], bdir / "contact.png")
    old_dir = deck / "source" / "slides"
    if old_dir.is_dir():
        pairs(slides, old_dir, sdir, bdir / "pairs.png")

    name = meta.get("file") or deck.name
    pptx = deck / f"{name}.pptx"
    build_pptx(meta, slides, deck, visuals, pptx)

    from PIL import Image
    for s in slides:
        box, (img, _) = media_box(s), media_for(s, deck, visuals)
        if box and img and s.n not in visuals:
            iw = Image.open(img).size[0]
            if iw < box[2] * 1280:
                print(f"warn  slide {s.n}: image is {iw}px wide - it will look soft at "
                      f"{round(box[2] * 1920)}px; find a larger one")
    missing = [s.n for s in slides if media_box(s) and media_for(s, deck, visuals)[0] is None]
    print(f"slides     {len(slides)}")
    print(f"pptx       {pptx}")
    print(f"preview    {deck / 'preview.html'}")
    print(f"contact    {bdir / 'contact.png'}")
    if old_dir.is_dir():
        print(f"pairs      {bdir / 'pairs.png'}")
        used = {k for s in slides for k in old_refs(s)}
        gone = sorted(int(p.stem) for p in old_dir.glob("*.png") if int(p.stem) not in used)
        if gone:
            print(f"old slides with no successor (dropped?): {', '.join(map(str, gone))}")
    if missing:
        print(f"placeholders on slides {', '.join(map(str, missing))}")
    for tag, rx in (("your story", r"\[your story:"), ("check", r"\[check\]")):
        hits = [s.n for s in slides for _ in re.findall(rx, s.notes + json.dumps(s.fields))]
        if hits:
            print(f"[{tag}] slots: {len(hits)} on slides {', '.join(map(str, sorted(set(hits))))}")
    for n, (_, px) in sorted(rendered.items()):
        if px is not None and px < MIN_TEXT_PX:
            print(f"warn  slide {n}: diagram labels render at ~{px:.0f}px - too small to read; "
                  "go top-to-bottom instead of a long left-right chain, or split the slide")
    for w in lint(slides):
        print("warn  " + w)


UA = "present-skill/1.0 (https://github.com/arnonrgo/modes)"


def _get(url: str) -> bytes:
    if urllib.parse.urlparse(url).scheme != "https":
        sys.exit(f"refusing non-https url: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def cmd_fetch(a) -> None:
    deck = Path(a.dir).resolve()
    out = deck / "images" / "_candidates"
    out.mkdir(parents=True, exist_ok=True)
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{a.query} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": a.n,
        "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1920})
    data = json.loads(_get(f"https://commons.wikimedia.org/w/api.php?{q}"))
    pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    if not pages:
        sys.exit(f"no Commons results for {a.query!r} - try a plainer, more literal query")
    for k, p in enumerate(pages, 1):
        ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
        url = ii.get("thumburl") or ii["url"]
        ext = Path(urllib.parse.urlparse(url).path).suffix.lower() or ".jpg"
        dest = out / f"{a.name}-{k}{ext}"
        dest.write_bytes(_get(url))
        artist = re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip() or "unknown"
        lic = m.get("LicenseShortName", {}).get("value", "see source")
        credit = f"{artist} · {lic} · Wikimedia Commons"
        dest.with_name(dest.name + ".credit").write_text(credit + "\n")
        print(f"{dest.relative_to(deck)}  {ii['width']}x{ii['height']}  {credit}")
        print(f"    {ii.get('descriptionurl', '')}")


MIN_PIC_AREA = .02     # of the slide; smaller pictures are logos and icons


def _pictures(shapes, ox=0, oy=0):
    """Yield picture shapes, descending into groups."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _pictures(sh.shapes)
        elif getattr(sh, "image", None) is not None:
            yield sh
        elif sh.is_placeholder and hasattr(sh, "image"):
            yield sh


def _cropped(sh, blob: bytes, ext: str) -> tuple[bytes, str, tuple[int, int]]:
    """Apply the pptx crop so the extracted picture is what the slide showed."""
    import io
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(blob))
    except Exception:
        return blob, ext, (0, 0)             # emf/wmf etc: keep the bytes as they are
    l, t, r, b = (getattr(sh, f"crop_{k}", 0) or 0 for k in ("left", "top", "right", "bottom"))
    if any((l, t, r, b)):
        w, h = im.size
        im = im.crop((round(l * w), round(t * h), round(w - r * w), round(h - b * h)))
        buf = io.BytesIO()
        fmt = "PNG" if ext == "png" or im.mode in ("RGBA", "P", "LA") else "JPEG"
        im.convert("RGB" if fmt == "JPEG" else im.mode).save(buf, fmt)
        return buf.getvalue(), fmt.lower().replace("jpeg", "jpg"), im.size
    return blob, ext, im.size


def cmd_import(a) -> None:
    from pptx import Presentation
    deck = Path(a.dir).resolve()
    src = Path(a.pptx).resolve()
    sdir, idir = deck / "source" / "slides", deck / "images" / "old"
    for d in (sdir, idir):
        d.mkdir(parents=True, exist_ok=True)
    prs = Presentation(src)
    SW, SH = prs.slide_width, prs.slide_height

    pdf = Path(a.pdf).resolve() if a.pdf else src.with_suffix(".pdf")
    if pdf.exists():
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(pdf)
        for i, pg in enumerate(doc, 1):
            pg.render(scale=W / pg.get_width()).to_pil().convert("RGB").save(sdir / f"{i:02d}.png")
        if len(doc) != len(prs.slides):
            print(f"warn  {pdf.name} has {len(doc)} pages, {src.name} has {len(prs.slides)} slides")
    else:
        print(f"warn  no {pdf.name}: export the deck as PDF too, so each old slide gets a render")

    seen: dict[str, str] = {}
    out = [f"# Old deck: {src.name}\n",
           "Inventory written by `present.py import`. Decide reuse per slide before writing "
           "deck.md - see templates/slides.md, \"Updating a deck\".\n"]
    for i, sl in enumerate(prs.slides, 1):
        out.append(f"## {i:02d}\n")
        if (sdir / f"{i:02d}.png").exists():
            out.append(f"render: source/slides/{i:02d}.png\n")
        texts = [sh.text_frame.text.strip() for sh in sl.shapes
                 if sh.has_text_frame and sh.text_frame.text.strip()]
        if texts:
            out.append("text:\n" + "\n".join("  " + t.replace("\n", "\n  ") for t in texts) + "\n")
        pics = []
        for k, sh in enumerate(_pictures(sl.shapes), 1):
            area = (sh.width or 0) * (sh.height or 0) / (SW * SH)
            if area < MIN_PIC_AREA:
                continue
            blob, ext, size = _cropped(sh, sh.image.blob, sh.image.ext)
            h = hashlib.sha1(blob).hexdigest()
            if h not in seen:
                name = f"s{i:02d}-{k}.{ext}"
                (idir / name).write_bytes(blob)
                seen[h] = name
                note = ""
            else:
                note = f"  (first on slide {int(seen[h][1:3])})"
            dims = f"{size[0]}x{size[1]}" if size[0] else ext
            pics.append(f"  images/old/{seen[h]}  {dims}  covers {area:.0%} of the slide{note}")
        if pics:
            out.append("pictures:\n" + "\n".join(pics) + "\n")
        notes = sl.notes_slide.notes_text_frame.text.strip() if sl.has_notes_slide else ""
        if notes:
            out.append("notes:\n  " + notes.replace("\n", "\n  ") + "\n")
    (deck / "source" / "old.md").write_text("\n".join(out))
    print(f"slides     {len(prs.slides)}  -> {sdir.relative_to(deck)}/")
    print(f"pictures   {len(seen)}  -> {idir.relative_to(deck)}/")
    print(f"inventory  {(deck / 'source' / 'old.md').relative_to(deck)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("dir"); b.set_defaults(fn=cmd_build)
    f = sub.add_parser("fetch"); f.add_argument("dir"); f.add_argument("name"); f.add_argument("query")
    f.add_argument("--n", type=int, default=4); f.set_defaults(fn=cmd_fetch)
    i = sub.add_parser("import"); i.add_argument("dir"); i.add_argument("pptx")
    i.add_argument("pdf", nargs="?"); i.set_defaults(fn=cmd_import)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
