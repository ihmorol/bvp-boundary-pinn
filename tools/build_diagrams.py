"""Build the methodology and architecture diagrams for the five-field BVP.

Both figures follow the style of methodology-flowchart-a4.pdf: one A4 landscape
page, numbered boxes, dashed green groups, yellow decision diamonds and short
labelled arrows. Every node, arrow and line of text is placed by hand below.

The build stops with an error if a line of text does not fit its box, two boxes
overlap, an arrow runs through a box or the text breaks the writing rule.

Run:
    uv run --no-project --with fonttools --with pymupdf python -I tools/build_diagrams.py
    ... python -I tools/build_diagrams.py --only detailed      # the six detailed pages only
    ... python -I tools/build_diagrams.py --only compact       # the one-page compact methodology
    ... python -I tools/build_diagrams.py --only overview      # one-page overview, every training step, no equations
    ... python -I tools/build_diagrams.py --only explained     # two pages: equations and values, then answers
    ... python -I tools/build_diagrams.py --only terms         # one page: how to say each symbol and word
    ... python -I tools/build_diagrams.py --only answers       # questions and answers with evidence: the overview, then the equations sheet

The detailed methodology (six pages, steps 1 to 72) goes to docs/methodology/figures/detailed/ and
is merged into docs/methodology/figures/bvp-methodology-detailed.pdf.

Outputs for each figure: NAME.html (editable source with embedded fonts),
NAME.pdf (vector, one A4 page), NAME.svg (vector, text as outlines) and
NAME-preview.png.
"""

from pathlib import Path
from html import escape, unescape
import argparse
import base64
import io
import math
import re
import subprocess
import tempfile

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1200, 848
FONT_DIR = Path("/usr/share/fonts/opentype/stix-word")
FONT_FILES = {
    (False, False): FONT_DIR / "STIX-Regular.otf",
    (True, False): FONT_DIR / "STIX-Bold.otf",
    (False, True): FONT_DIR / "STIX-Italic.otf",
    (True, True): FONT_DIR / "STIX-BoldItalic.otf",
}
BANNED = ["delve", "moreover", "furthermore", "underscore", "leverage", "utilize", "seamless",
          "robust", "comprehensive", "pivotal", "transformative", "tapestry", "synergy"]

INK = "#1f2328"
ARROW = "#3b4049"
GROUP = "#3d7a58"
TONES = {
    "peach": ("#fcebe1", "#e3a98a", "#b9532b"),
    "blue": ("#e9effb", "#8ea3dc", "#2f4a9a"),
    "purple": ("#f1ebfa", "#a993d6", "#6b4bb3"),
    "green": ("#e3f3ea", "#82c3a1", "#23735a"),
    "cyan": ("#e4f2f7", "#86bcd0", "#2e6f8e"),
    "gray": ("#f1f2f4", "#a4a9b1", "#4b5361"),
    "orange": ("#fef1e3", "#e2a256", "#c4691b"),
    "red": ("#fbe7e3", "#e2a092", "#b0443a"),
    "white": ("#ffffff", "#8ea3dc", "#2f4a9a"),
}
DIAMOND = ("#fdf3c7", "#d8b443")


# ---------------------------------------------------------------- text

class Metrics:
    def __init__(self):
        self.fonts = {}
        for key, path in FONT_FILES.items():
            font = TTFont(path)
            self.fonts[key] = (font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm)

    def width(self, text, size, bold, italic):
        cmap, hmtx, upem = self.fonts[(bold, italic)]
        total = 0
        for char in text:
            glyph = cmap.get(ord(char))
            if glyph is None:
                raise SystemExit(f"glyph missing for {char!r} (U+{ord(char):04X})")
            total += hmtx[glyph][0]
        return total * size / upem


METRICS = None


def parse(markup, italic=False, shift=0):
    """Split markup into runs. *x* is italic, _{x} is a subscript, ^{x} a superscript.

    SVG collapses runs of spaces, so every space after the first becomes a no-break space: a gap
    written as three spaces is drawn as three spaces, as measured."""
    markup = re.sub(r" {2,}", lambda m: " " + " " * (len(m.group()) - 1), markup)
    runs, buffer, i = [], "", 0
    while i < len(markup):
        char = markup[i]
        if char == "*":
            if buffer:
                runs.append((buffer, italic, shift))
                buffer = ""
            italic = not italic
            i += 1
        elif char in "_^" and markup[i + 1:i + 2] == "{":
            if buffer:
                runs.append((buffer, italic, shift))
                buffer = ""
            depth, j = 1, i + 2
            while depth:
                depth += {"{": 1, "}": -1}.get(markup[j], 0)
                j += 1
            runs += parse(markup[i + 2:j - 1], italic, 1 if char == "_" else -1)
            i = j
        else:
            buffer += char
            i += 1
    if buffer:
        runs.append((buffer, italic, shift))
    return runs


def plain(markup):
    return "".join(run[0] for run in parse(markup))


def measure(markup, size, bold=False):
    return sum(METRICS.width(text, size * (0.72 if shift else 1), bold, italic)
               for text, italic, shift in parse(markup))


def text_svg(markup, x, y, size, bold=False, anchor="middle", fill=INK, extra=""):
    parts, offset = [], 0.0
    for text, italic, shift in parse(markup):
        target = {0: 0.0, 1: size * 0.28, -1: -size * 0.38}[shift]
        attrs = []
        if target != offset:
            attrs.append(f'dy="{target - offset:.2f}"')
            offset = target
        if italic:
            attrs.append('font-style="italic"')
        if shift:
            attrs.append(f'font-size="{size * 0.72:.2f}"')
        parts.append(f'<tspan {" ".join(attrs)}>{escape(text)}</tspan>' if attrs else escape(text))
    weight = ' font-weight="bold"' if bold else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
            f'fill="{fill}"{weight}{extra}>{"".join(parts)}</text>')


# ---------------------------------------------------------------- scene

class Scene:
    def __init__(self, name, title, caption):
        self.name, self.title, self.caption = name, title, caption
        self.layers = {"groups": [], "arrows": [], "nodes": [], "labels": []}
        self.nodes, self.label_boxes, self.paths, self.strings = [], [], [], []
        self.errors, self.groups, self.tabs = [], [], []

    # -- checks ----------------------------------------------------------
    def fit(self, markup, size, bold, room, where):
        self.strings.append(plain(markup))
        width = measure(markup, size, bold)
        if width > room:
            self.errors.append(f"{where}: '{plain(markup)}' is {width:.0f}px, room {room:.0f}px")

    def add_node(self, key, x, y, w, h, kind="rect", inner=False):
        if x < 8 or y < 8 or x + w > W - 8 or y + h > H - 8:
            self.errors.append(f"{key}: outside the page")
        self.nodes.append(dict(key=key, x=x, y=y, w=w, h=h, kind=kind, inner=inner))

    # -- shapes ----------------------------------------------------------
    def group(self, x, y, w, h, tab):
        tab = tab.upper()
        tw = measure(tab, 11.5, True) + 0.8 * len(tab) + 30
        self.strings.append(tab)
        self.layers["groups"].append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" stroke="{GROUP}" '
            f'stroke-width="1.6" stroke-dasharray="7 5"/>'
            f'<rect x="{x + 16}" y="{y - 12}" width="{tw:.1f}" height="24" rx="12" fill="#2f5d46"/>'
            + text_svg(tab, x + 16 + tw / 2, y + 4.2, 11.5, True, fill="#ffffff", extra=' letter-spacing="0.8"'))
        self.label_boxes.append((f"tab {tab}", x + 16, y - 12, tw, 24))
        self.groups.append((tab, x, y, w, h))
        self.tabs.append(dict(key=f"tab {tab}", x=x + 16, y=y - 12, w=tw, h=24, kind="rect", inner=False))

    def box(self, key, x, y, w, h, tone, number, title, lines=(), size=12.5, thick=False):
        fill, stroke, badge = TONES[tone]
        self.add_node(key, x, y, w, h)
        width = 2 if thick else 1.3
        out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>']
        if number is not None:
            out.append(f'<circle cx="{x + 20}" cy="{y + 20}" r="10.5" fill="{badge}"/>')
            out.append(text_svg(str(number), x + 20, y + 24.2, 11.5, True, fill="#ffffff"))
            self.strings.append(str(number))
        lines = list(lines)
        block = 14 + (21 + (len(lines) - 1) * 17 + 4 if lines else 4)
        top = y + (h - block) / 2 + 13
        if number is not None:
            top = max(top, y + 23)
        self.fit(title, 15, True, w - 2 * 40 if number is not None else w - 28, f"{key} title")
        out.append(text_svg(title, x + w / 2, top, 15, True))
        for i, line in enumerate(lines):
            self.fit(line, size, False, w - 28, f"{key} line {i + 1}")
            out.append(text_svg(line, x + w / 2, top + 21 + i * 17, size))
        if top + 21 + (len(lines) - 1) * 17 + 3 > y + h - 4:
            self.errors.append(f"{key}: text runs past the bottom edge")
        self.layers["nodes"].append("".join(out))

    def cell(self, key, x, y, w, h, title, line, stroke="#8ea3dc"):
        self.add_node(key, x, y, w, h, inner=True)
        self.fit(title, 12.5, True, w - 16, f"{key} title")
        self.fit(line, 11.5, False, w - 16, f"{key} line")
        self.layers["nodes"].append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="{stroke}" stroke-width="1.1"/>'
            + text_svg(title, x + w / 2, y + h / 2 - 3, 12.5, True)
            + text_svg(line, x + w / 2, y + h / 2 + 13, 11.5))

    def frame(self, key, x, y, w, h, tone, number, title):
        """A box whose body is drawn by separate cells."""
        fill, stroke, badge = TONES[tone]
        self.add_node(key, x, y, w, h)
        self.fit(title, 15, True, w - 80, f"{key} title")
        badge_svg = ""
        if number is not None:
            badge_svg = (f'<circle cx="{x + 20}" cy="{y + 20}" r="10.5" fill="{badge}"/>'
                         + text_svg(str(number), x + 20, y + 24.2, 11.5, True, fill="#ffffff"))
        self.layers["nodes"].append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
            + badge_svg + text_svg(title, x + w / 2, y + 26, 15, True))

    def diamond(self, key, cx, cy, w, h, title, lines=()):
        self.add_node(key, cx - w / 2, cy - h / 2, w, h, kind="diamond")
        fill, stroke = DIAMOND
        points = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        out = [f'<polygon points="{points}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>']
        rows = [(title, 13.5, True)] + [(line, 11.5, False) for line in lines]
        heights = [16] + [14] * len(lines)
        y = cy - sum(heights) / 2 + 12
        for (markup, size, bold), step in zip(rows, heights):
            # usable half-width shrinks linearly with distance from the centre line
            far = max(abs(y - size * 0.75 - cy), abs(y + size * 0.2 - cy))
            room = 2 * (w / 2) * (1 - far / (h / 2)) - 14
            self.fit(markup, size, bold, room, f"{key} '{plain(markup)}'")
            out.append(text_svg(markup, cx, y, size, bold))
            y += step
        self.layers["nodes"].append("".join(out))

    def arrow(self, points, dashed=False, inner=False, color=ARROW):
        points = [tuple(map(float, p)) for p in points]
        (x0, y0), (x1, y1) = points[-2], points[-1]
        length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        trimmed = points[:-1] + [(x1 - (x1 - x0) / length * 4, y1 - (y1 - y0) / length * 4)]
        d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in trimmed)
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        marker = "head-green" if color == GROUP else "head"
        self.layers["arrows"].append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.6"{dash} marker-end="url(#{marker})"/>')
        self.paths.append((points, inner))

    def label(self, markup, x, y, anchor="middle", bold=False, size=10.5, rotate=False, color=ARROW, italic_note=False):
        self.strings.append(plain(markup))
        width = measure(markup, size, bold)
        extra = f' transform="rotate(-90 {x} {y})"' if rotate else ""
        self.layers["labels"].append(text_svg(markup, x, y, size, bold, anchor, color, extra))
        left = {"middle": x - width / 2, "start": x, "end": x - width}[anchor]
        if rotate:
            self.label_boxes.append((plain(markup), x - size * 0.8, y - width / 2, size, width))
        else:
            self.label_boxes.append((plain(markup), left, y - size * 0.75, width, size))

    # -- validation ------------------------------------------------------
    @staticmethod
    def inside(node, px, py, pad=1.5):
        if node["kind"] == "diamond":
            cx, cy = node["x"] + node["w"] / 2, node["y"] + node["h"] / 2
            return abs(px - cx) / (node["w"] / 2) + abs(py - cy) / (node["h"] / 2) < 1 - pad / min(node["w"], node["h"]) * 2
        return (node["x"] + pad < px < node["x"] + node["w"] - pad
                and node["y"] + pad < py < node["y"] + node["h"] - pad)

    def validate(self):
        outer = [n for n in self.nodes if not n["inner"]]
        for i, a in enumerate(outer):
            for b in outer[i + 1:]:
                if (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
                        and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]):
                    self.errors.append(f"{a['key']} overlaps {b['key']}")
        for points, inner in self.paths:
            if inner:
                continue
            samples = []
            for (x0, y0), (x1, y1) in zip(points, points[1:]):
                steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / 2))
                samples += [(x0 + (x1 - x0) * k / steps, y0 + (y1 - y0) * k / steps) for k in range(steps + 1)]
            for px, py in samples[2:-2]:
                for node in outer + self.tabs:
                    if self.inside(node, px, py):
                        self.errors.append(f"arrow {points[0]}->{points[-1]} crosses {node['key']}")
                        break
                else:
                    continue
                break
        for name, x, y, w, h in self.label_boxes:
            if name.startswith("tab"):
                continue
            for group, gx, gy, gw, gh in self.groups:
                cut_x = any(x < edge < x + w for edge in (gx, gx + gw)) and y < gy + gh and gy < y + h
                cut_y = any(y < edge < y + h for edge in (gy, gy + gh)) and x < gx + gw and gx < x + w
                if cut_x or cut_y:
                    self.errors.append(f"label '{name}' sits on the border of group {group}")
            for node in outer:
                if node["kind"] == "diamond":
                    probes = [(x + w * i / 4, y + h * j / 2) for i in range(5) for j in range(3)]
                    hit = any(self.inside(node, px, py, pad=0) for px, py in probes)
                else:
                    hit = x < node["x"] + node["w"] and node["x"] < x + w and y < node["y"] + node["h"] and node["y"] < y + h
                if hit:
                    self.errors.append(f"label '{name}' overlaps {node['key']}")
        text = " ".join(self.strings + [self.title, self.caption]).lower()
        for word in BANNED:
            if re.search(rf"\b{word}", text):
                self.errors.append(f"banned word: {word}")
        if "—" in text or "–" in text:
            self.errors.append("dash character found; use a period, comma or colon")
        if self.errors:
            raise SystemExit(f"{self.name}: layout check failed\n  " + "\n  ".join(self.errors))

    # -- output ----------------------------------------------------------
    def svg(self):
        defs = (f'<defs>'
                f'<marker id="head" viewBox="0 0 10 10" refX="5.6" refY="5" markerWidth="9" markerHeight="9" '
                f'markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{ARROW}"/></marker>'
                f'<marker id="head-green" viewBox="0 0 10 10" refX="5.6" refY="5" markerWidth="9" markerHeight="9" '
                f'markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{GROUP}"/></marker>'
                f'</defs>')
        body = "".join(self.layers["groups"] + self.layers["arrows"] + self.layers["nodes"] + self.layers["labels"])
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
                f'aria-label="{escape(self.caption)}" font-family="Diagram Serif, STIX, serif">'
                f'<rect width="{W}" height="{H}" fill="#ffffff"/>{defs}{body}</svg>')


# ---------------------------------------------------------------- figures

def methodology():
    s = Scene("bvp-methodology", "BVP PINN methodology",
              "Methodology for the five-field boundary problem in four gated stages: fix the case and "
              "pass the software tests, build a classical reference for checking only, train four arms "
              "for five seeds each, then test against the reference and report every outcome.")

    # stage 1: case and code
    s.group(46, 24, 1108, 136, "1 · Case and code")
    s.box("case", 66, 46, 250, 76, "peach", 1, "Locked case", [
        "Eqs. 14 to 19 for *f*, *g*, *θ*, *φ*, *χ*", "22 supervisor values, steady form"], size=12)
    s.box("sizes", 340, 46, 250, 76, "purple", 2, "Wall coefficient sizes", [
        "*q* = *h* = 0.2 at *η* = 0: terms reach 250", "fixed residual scales from *η* only"], size=12)
    s.box("tests", 614, 46, 250, 76, "cyan", 3, "Software tests", [
        "pytest: equations against SymPy,", "derivatives, BCs, optimizers"], size=12)
    s.diamond("pass", 980, 84, 200, 76, "All tests pass?", ["every one"])
    s.arrow([(316, 84), (340, 84)])
    s.arrow([(590, 84), (614, 84)])
    s.arrow([(864, 84), (880, 84)])
    s.arrow([(980, 122), (980, 142), (739, 142), (739, 122)])
    s.label("NO: fix the code", 860, 138)
    s.arrow([(1080, 84), (1112, 84), (1112, 178), (290, 178), (290, 218)])
    s.label("YES", 1096, 77, bold=True)

    # stage 2: reference, used only for checking
    s.group(46, 196, 1108, 134, "2 · Reference")
    s.box("system", 66, 218, 250, 76, "cyan", 4, "First-order system", [
        "12 states, same 22 values", "SciPy solve_bvp, mesh dense at the wall"], size=12)
    s.box("converge", 340, 218, 250, 76, "cyan", 5, "Convergence checks", [
        "tolerance 10^{−5} to 10^{−8}, three solvers", "*L* = 20 to 10 240, branch search"], size=12)
    s.diamond("converged", 710, 256, 200, 76, "Converged?", ["every check agrees"])
    s.box("curves", 850, 212, 284, 46, "cyan", None, "Reference curves", [
        "check only, never a training label"], size=12)
    s.box("unverified", 850, 266, 284, 46, "red", None, "Unverified reference", [
        "PINN may still run; no accuracy claim"], size=12)
    s.arrow([(316, 256), (340, 256)])
    s.arrow([(590, 256), (610, 256)])
    s.arrow([(810, 256), (830, 256), (830, 235), (850, 235)])
    s.label("YES", 818, 226, bold=True)
    s.arrow([(710, 294), (710, 304), (850, 304)])
    s.label("NO", 722, 320, anchor="start", bold=True)
    s.arrow([(290, 330), (290, 388)])
    s.label("then train", 298, 352, anchor="start")

    # stage 3: training, per seed
    s.group(46, 366, 1108, 300, "3 · Train 4 arms, 5 seeds")
    s.box("points", 66, 388, 252, 76, "blue", 6, "Point sets", [
        "2000 points, stretched to the wall", "monitor set kept apart"], size=12)
    s.box("net", 342, 388, 252, 76, "purple", 7, "Network and loss", [
        "*η* → 4 tanh layers of 40 → 5 fields", "B1 to B12 built in; loss R14 to R18"], size=12)
    s.box("adam", 618, 388, 252, 76, "green", 8, "Adam training", [
        "rate 10^{−3} to 10^{−4}, 20000 steps", "smooth start profile, log scale"], size=12)
    s.box("lbfgs", 894, 388, 240, 76, "green", 9, "Refine: L-BFGS, LM", [
        "weights frozen; Levenberg-Marquardt", "each stage kept only if it helps"], size=12)
    s.arrow([(318, 426), (342, 426)])
    s.arrow([(594, 426), (618, 426)])
    s.arrow([(870, 426), (894, 426)])
    s.diamond("finite", 1014, 532, 220, 76, "All values finite?", ["in every stage"])
    s.arrow([(1014, 464), (1014, 494)])
    s.box("pick", 618, 494, 252, 76, "blue", 10, "Accept or reject", [
        "Newton-step error estimate, tail", "never the reference; rejects stay"], size=12)
    s.arrow([(904, 532), (870, 532)])
    s.label("YES", 887, 524, bold=True)
    s.box("stop", 894, 596, 240, 52, "red", None, "Stop and save", [
        "first bad term; last good checkpoint kept"], size=12)
    s.arrow([(1014, 570), (1014, 596)])
    s.label("NO", 1024, 587, anchor="start", bold=True)
    s.arrow([(618, 532), (192, 532), (192, 464)], dashed=True, color=GROUP)
    s.label("next run", 405, 525, color=GROUP, bold=True)

    # stage 4: test and report
    s.arrow([(744, 570), (744, 680), (290, 680), (290, 730)])
    s.label("after 20 runs", 752, 600, anchor="start")
    s.arrow([(1134, 235), (1174, 235), (1174, 694), (330, 694), (330, 730)])
    s.label("reference curves, check only", 1000, 689)
    s.group(46, 708, 1108, 124, "4 · Test and report")
    s.box("final", 66, 730, 290, 76, "gray", 11, "Test against the reference", [
        "fields, wall values, every R and B", "time against solve_bvp at equal error"], size=12)
    s.diamond("targets", 486, 768, 220, 76, "Same in all 5 seeds?", ["rule G6 for every claim"])
    s.box("sense", 624, 730, 240, 76, "gray", 12, "Compare the arms", [
        "B1 to B3 against B0, paired seeds", "retention per window, cost"], size=12)
    s.box("report", 888, 730, 246, 76, "orange", 13, "Report", [
        "fields, wall quantities, errors, cost", "or the failure with its cause"], size=12, thick=True)
    s.arrow([(356, 768), (376, 768)])
    s.arrow([(596, 768), (624, 768)])
    s.label("YES", 610, 760, bold=True)
    s.arrow([(864, 768), (888, 768)])
    s.arrow([(486, 806), (486, 820), (1011, 820), (1011, 806)])
    s.label("NO: no consistent effect", 740, 816)
    return s


def architecture():
    s = Scene("bvp-pinn-architecture", "BVP PINN architecture",
              "One training step of the five-field PINN: points pass through one shared network, "
              "Taylor-mode jets give the derivatives, a boundary layer builds in all twelve conditions, "
              "the locked coefficients turn the fields into equation errors, and one scalar loss updates "
              "the weights. Checks and the classical reference stay outside the loss.")

    s.box("setup", 46, 16, 1108, 92, "peach", 1, "One network: equations in the loss, conditions in the output", [
        "the network maps a position *η* to five fields; all 12 boundary conditions are built into the output; "
        "the 22 coefficients are fixed numbers, never trained",
        "same loop as the Lorenz PINN; the bottom row lists the four things that change for this boundary problem"])

    s.group(46, 136, 1108, 432, "One training step, repeated")

    s.box("points", 66, 164, 196, 92, "blue", 2, "Input points", [
        "*N* interior points in (0, *L*)", "plus the two ends *η* = 0, *L*"])
    s.frame("net", 288, 164, 366, 92, "blue", 3, "Shared network")
    cells = [("log map", "log(1 + *η*/0.1)"), ("4 tanh layers", "40 units each"), ("linear", "40 to 5 outputs")]
    for i, (title, line) in enumerate(cells):
        x = 298 + i * 120
        s.cell(f"cell {title}", x, 196, 106, 50, title, line)
        if i:
            s.arrow([(x - 14, 221), (x, 221)], inner=True)
    s.box("fields", 680, 164, 250, 92, "purple", 4, "Fields and derivatives", [
        "*f* to *f* ^{(4)}; *g*, *θ*, *φ*, *χ* to second order",
        "Taylor jets, one forward pass"], size=12)
    s.arrow([(262, 210), (288, 210)])
    s.arrow([(654, 210), (680, 210)])

    s.box("bcs", 380, 296, 260, 72, "cyan", 6, "Boundary layer", [
        "B1 to B12 exact for any weights", "end values set fixed shapes"], size=12)
    s.box("case", 666, 296, 234, 72, "peach", 7, "Locked case", [
        "22 coefficients from the supervisor", "fixed: not trained, not tuned"], size=12)
    s.box("res", 926, 296, 208, 72, "purple", 5, "Equation errors", [
        "R14 to R18 at interior points", "original Eqs. 14 to 18"], size=12)
    s.arrow([(930, 210), (1030, 210), (1030, 296)])
    s.label("interior", 980, 203)
    s.arrow([(720, 256), (720, 276), (510, 276), (510, 296)])
    s.label("ends *η* = 0, *L*", 615, 270)
    s.arrow([(666, 332), (640, 332)])
    s.arrow([(900, 332), (926, 332)])

    s.box("update", 66, 296, 274, 72, "green", 9, "Backward pass and update", [
        "*G* = ∇_{*w*}*J* through all derivatives", "Adam, then L-BFGS and LM"], size=12)
    s.arrow([(300, 296), (300, 256)])
    s.label("new weights", 308, 282, anchor="start")

    s.box("loss", 380, 408, 754, 72, "green", 8, "One scalar loss", [
        "*J* = mean over points of Σ_{*i*} (*s*_{*i*}(*η*) *R*_{*i*})^{2}    with *i* = 14, …, 18",
        "fixed scales *s*(*η*) from *η* and the locked values; no reference data in the loss"])
    s.arrow([(1030, 368), (1030, 408)])

    s.diamond("finite", 203, 444, 230, 72, "All finite?", ["errors, loss, gradients"])
    s.arrow([(380, 444), (318, 444)])
    s.arrow([(203, 408), (203, 368)])
    s.label("YES", 211, 393, anchor="start", bold=True)
    s.arrow([(203, 480), (203, 524), (380, 524)])
    s.label("NO", 211, 500, anchor="start", bold=True)
    s.box("stop", 380, 498, 300, 52, "red", None, "Stop and save the failure", [
        "first non-finite term, nothing masked"], size=12)

    s.group(46, 600, 1108, 112, "Checks outside the loss")
    s.arrow([(66, 350), (56, 350), (56, 660), (80, 660)], dashed=True, color=GROUP)
    s.label("saved weights", 64, 584, anchor="start", color=GROUP, bold=True)
    s.box("monitor", 80, 624, 250, 72, "gray", 10, "Monitor points", [
        "separate set, never in a gradient", "a refine stage kept only if it helps"], size=12)
    s.box("pick", 356, 624, 264, 72, "blue", 11, "Accept or reject", [
        "Newton-step error estimate (C++)", "decaying tail; rejects stay in tables"], size=12)
    s.box("final", 646, 624, 254, 72, "gray", 12, "Final test", [
        "fields, wall values, every R and B", "errors against the reference"], size=12)
    s.box("ref", 926, 624, 208, 72, "cyan", 13, "Classical reference", [
        "solve_bvp, 12 first-order states", "comparison only, never a label"], size=12)
    s.arrow([(330, 660), (356, 660)])
    s.arrow([(620, 660), (646, 660)])
    s.arrow([(926, 660), (900, 660)])

    # bottom row: what changes from the Lorenz PINN
    s.frame("lorenz", 46, 732, 1108, 100, "gray", None, "Changed from the Lorenz PINN")
    changes = [("time *t* → position *η*", "one interval [0, *L*], no time windows"),
               ("exact initial value → 12 conditions", "six at each end, all built in"),
               ("first derivatives → up to fourth", "Taylor jets for *f* ^{(4)}"),
               ("3 outputs → 5 outputs", "*f*, *g*, *θ*, *φ*, *χ* from one network")]
    for i, (title, line) in enumerate(changes):
        s.cell(f"change {i + 1}", 60 + i * 274, 764, 258, 56, title, line, stroke="#a4a9b1")
    return s


# ---------------------------------------------------------------- detailed methodology, six pages
#
# The same page size, fonts and shapes as the one-page methodology, one page per part of the code.
# Steps are numbered 1 to 72 across the pages. Every equation is the reduced form with the locked
# values put in (docs/problem/simplified-equations.md); the numbers were checked against
# src/bvp_pinn/reference/equations.py at random states on 2026-11-26.

PAGES = 6


def row(s, y, h, items, x0=66, x1=1134, gap=24, arrows=True, size=12):
    """A row of boxes. items: (key, tone, number, title, lines, width or None); None shares the rest."""
    fixed = sum(item[5] for item in items if item[5])
    free = sum(1 for item in items if not item[5])
    rest = (x1 - x0 - gap * (len(items) - 1) - fixed) / max(free, 1)
    spans, x = [], x0
    for key, tone, number, title, lines, width in items:
        w = round(width or rest)
        s.box(key, round(x), y, w, h, tone, number, title, lines, size=size)
        spans.append((round(x), w))
        x += w + gap
    if arrows:
        for (xa, wa), (xb, _) in zip(spans, spans[1:]):
            s.arrow([(xa + wa, y + h / 2), (xb, y + h / 2)])
    return spans


def page_label(s, k, topic):
    s.label(f"Detailed methodology · page {k} of {PAGES} · {topic}", 1154, 843, anchor="end", size=10)


def detail_problem():
    s = Scene("bvp-detail-1-problem", "Detailed methodology 1: the fixed problem",
              "Page 1 of the detailed methodology: the locked case, Eqs. 14 to 18 and the twelve boundary "
              "conditions with the supervisor values put in, and the one transcription every solver uses.")
    s.group(46, 24, 1108, 120, "1 · Locked case")
    row(s, 46, 76, [
        ("values", "peach", 1, "Locked values", [
            "22 supervisor values; case file SHA-256 pinned", "read-only; checked before every solve and run"], None),
        ("subs", "peach", 2, "Substitutions", [
            "*q* = *h* = *η* + 0.2,    *A* = 1 − 0.8*θ*", "*δ*^{∗} = 0: every unsteady term drops"], None),
        ("domain", "peach", 3, "Unknowns and domain", [
            "*f*, *g*, *θ*, *φ*, *χ* on 0 ≤ *η* ≤ *L* = 20", "*η* → ∞ is replaced by conditions at *L*"], None)])
    s.arrow([(600, 122), (600, 198)])

    s.group(46, 176, 1108, 236, "2 · Equations")
    row(s, 198, 92, [
        ("r14", "purple", None, "Eq. 14 · momentum, fourth order in *f*", [
            "1.5(*f*^{(4)} + 2*f*‴/*q* − *f*″/*q*^{2} + *f*′/*q*^{3}) + 0.2(*ff*‴ − *f*′*f*″)/*q*",
            "+ 0.2(*ff*″ − *f*′^{2})/*q*^{2} − 0.2*ff*′/*q*^{3} − 5(*f*″ + *f*′/*q*)",
            "− 0.5(*g*″ + *g*′/*q*) − 0.4(*θ*′ − 3*θ*/*q*)/*q*^{4} = 0"], 640),
        ("r15", "purple", None, "Eq. 15 · micro-rotation *g*", [
            "1.25(*g*″ + *g*′/*q*) − 0.25(*f*″ + *f*′/*q* + 2*g*)",
            "− 0.2(*f*′*g* − *fg*′)/*q* = 0"], None)], arrows=False)
    row(s, 314, 76, [
        ("r16", "purple", None, "Eq. 16 · temperature *θ*, times Pr = 8.8", [
            "(1 + 0.5*A*^{3})(*θ*″ + *θ*′/*q*) + (0.3 − 1.2*A*^{2})*θ*′^{2} + 0.1*θ*′*φ*′",
            "+ 1.76*fθ*′/*q* + 0.2(*θ* − 0.1)(0.2*f*(1 − 2/*q*^{2}) − 2*f*′)/*q*^{4} = 0"], 560),
        ("r17", "purple", None, "Eq. 17 · *φ*, times 8.8", [
            "*φ*″ + *φ*′/*q* + 3(*θ*″ + *θ*′/*q*)", "+ 1.76*fφ*′/*q* = 0"], 232),
        ("r18", "purple", None, "Eq. 18 · *χ*", [
            "*χ*″ + *χ*′/*q* + 0.2*fφ*/*q*", "+ (5/22)(*χφ*″ + *χ*′*φ*′) = 0"], None)], arrows=False)
    s.arrow([(420, 390), (420, 466)])

    s.group(46, 444, 1108, 236, "3 · Conditions")
    row(s, 466, 92, [
        ("wall", "cyan", None, "B1 to B6 at the wall, *η* = 0", [
            "B1: 1.5*f*′ = 1 + 0.1*f*″    B2: *f* = *φ*′/44    B3: *g* = −0.3*f*″",
            "B4: −*θ*′ = 0.998 − *θ* + 1.25(1 − 0.8*θ*)^{4}",
            "B5: *φ*′ = −3*θ*′    B6: *χ* = 1"], 520),
        ("far", "cyan", None, "B7 to B12 at the far end, *η* = *L* = 20", [
            "B7: *f*′ = 0    B8: *f*″ = 0    B9: *g* = 0    B12: *χ* = 0",
            "B10: *θ*′ = −*mθ*/20.2    B11: *φ*′ = −(*m*_{p}*φ* − 3*mθ*)/20.2",
            "*m* = 1.76*f*(*L*)/(1 + 0.5*A*^{3}),    *m*_{p} = 1.76*f*(*L*)"], None)], arrows=False)
    row(s, 582, 76, [
        ("kind", "gray", None, "Linear or not", [
            "linear: B1 to B3, B5 to B9, B12", "nonlinear: B4; B10, B11 in the form at *L*"], None),
        ("pinn", "gray", None, "In the PINN", [
            "all 12 exact for any weights (hard)", "the loss holds only R14 to R18"], None),
        ("ref", "gray", None, "In the reference", [
            "all 12 as boundary residuals", "B10, B11 keep the decaying modes, *m* > 0"], None)], arrows=False)
    s.arrow([(300, 658), (300, 734)])

    s.group(46, 712, 1108, 120, "4 · Solvers")
    row(s, 734, 76, [
        ("shared", "blue", 4, "One transcription", [
            "equations.py writes Eqs. 14 to 18 and B1 to B12 once,", "for NumPy (reference) and PyTorch (PINN)"], None),
        ("guards", "blue", 5, "Guards", [
            "a SymPy copy and the C++ engine test it; a run refuses", "other values, unknown settings and any other *L*"], None)])
    page_label(s, 1, "the fixed problem")
    return s


def detail_reference():
    s = Scene("bvp-detail-2-reference", "Detailed methodology 2: the classical reference",
              "Page 2 of the detailed methodology: the reference solve with SciPy solve_bvp, its checks at "
              "L = 20, the export, and the independent solvers and error bars.")
    s.group(46, 24, 1108, 220, "5 · Solve the reference")
    row(s, 46, 76, [
        ("first", "cyan", 6, "First-order form", [
            "12 states *f*, *f*′, *f*″, *f*‴, *g*, *g*′, *θ*, *θ*′, *φ*, *φ*′, *χ*, *χ*′",
            "*MH* = −*r*_{0} gives *H* = (*f*^{(4)}, *g*″, *θ*″, *φ*″, *χ*″)"], None),
        ("mesh", "cyan", 7, "Mesh and start", [
            "400 nodes, first step 10^{−3}, dense at the wall",
            "start *c* + *d*e^{−*rη*}: meets B1 to B3, B5, B6"], None),
        ("scan", "cyan", 8, "Branch scan", [
            "*L* = 10, tol 10^{−5}: 4 rates × 12 *θ*(0) = 48 starts",
            "grouped by wall values: branches A and B"], None)])
    s.arrow([(964, 122), (964, 134), (236, 134), (236, 146)])
    row(s, 146, 76, [
        ("tol", "cyan", 9, "Tolerance ladder", [
            "tol 10^{−5} → 10^{−8}, bc_tol = tol, ≤ 10^{5} nodes", "V4: the two tightest agree to 10^{−4}"], None),
        ("lad", "cyan", 10, "Domain ladder", [
            "*L* = 10, 20, 40, 80, 160, each from the last", "V5: change to next *L*; zero-at-*L* ladder for figures"], None),
        ("decay", "cyan", 11, "Far decay", [
            "*m* = 1.76*f*(*L*)/(1 + 0.5*A*_{*L*}^{3}) > 0",
            "A: *m* = 0.239, decays;   B: *m* < 0, no decay"], None)])
    s.arrow([(964, 222), (964, 234), (300, 234), (300, 298)])

    s.group(46, 276, 1108, 284, "6 · Checks at L = 20")
    row(s, 298, 76, [
        ("bc", "cyan", 12, "Conditions", ["V7: max |B_{*i*}| ≤ 10^{−8}", "V9: (1 + 0.5*A*^{3})/8.8 > 0"], None),
        ("core", "cyan", 13, "Core, then *χ*", ["V8: ten states without *χ*,", "then *χ* as a linear problem"], None),
        ("rk", "cyan", 14, "Runge-Kutta shooting", ["V10: 40 segments, DOP853,", "rtol 10^{−11}, Newton on joins"], None),
        ("slope", "cyan", 15, "Slope check", ["V12: spline slope of each curve", "equals the next saved state"], None)])
    s.diamond("g3", 1009, 436, 210, 72, "All pass?", ["gate G3, fixed *L*"])
    s.arrow([(1009, 374), (1009, 400)])
    s.box("export", 620, 398, 260, 76, "cyan", 16, "Export", [
        "4 001 points, first step 5 × 10^{−4}", "*z*, *H*, meta, SHA-256; study, figures"], size=12)
    s.arrow([(904, 436), (880, 436)])
    s.label("YES", 892, 428, bold=True)
    s.box("refA", 66, 398, 340, 76, "orange", 17, "Reference A, *L* = 20", [
        "*θ*(0) = 0.25019,  *θ*′(0) = −1.25944,  *f*″(0) = −4.20330",
        "*φ*(0) = −0.12015,  *φ*′(0) = 3.77831,  *g*′(0) = −2.87130"], size=12)
    s.arrow([(620, 436), (406, 436)])
    s.box("noref", 884, 492, 250, 52, "red", None, "Not a target", ["no accuracy claim against it"], size=12)
    s.arrow([(1009, 472), (1009, 492)])
    s.label("NO", 1019, 486, anchor="start", bold=True)
    s.arrow([(300, 474), (300, 614)])

    s.group(46, 592, 1108, 240, "7 · Cross-checks")
    row(s, 614, 92, [
        ("box", "gray", 18, "C++ box scheme", [
            "(*z*_{*j*+1} − *z*_{*j*})/Δ*η* = *F* at the midpoint", "Newton, banded LU, 5 mesh levels",
            "order 2; Richardson value"], None),
        ("defl", "gray", 19, "Branch search", [
            "deflation: ∏_{*i*}(‖*z* − *r*_{*i*}‖^{−2} + 1)", "52 starts, 105 Newton runs", "only branches A and B"], None),
        ("bars", "gray", 20, "Error bars", [
            "mesh: GCI of the 3 finest levels", "*L*: *v*(*L*) = *v*_{∞} + *cL*^{−*p*}",
            "two far forms, *L* = 20 to 10 240"], None),
        ("lstudy", "gray", 21, "L study", [
            "*L* = 8 to 160, both far forms", "*L* error at 20: 1.6 to 3.3 × 10^{−4}",
            "*φ*(0) 1.8 × 10^{−3};  *χ*′(0) no limit"], None)])
    s.arrow([(1009, 706), (1009, 734)])
    s.box("use", 600, 734, 534, 76, "orange", 22, "Reference for checking only", [
        "A is compared with the PINN after training, never a training label",
        "B only names the nearest branch of a run"], size=12, thick=True)
    page_label(s, 2, "the classical reference")
    return s


def detail_model():
    s = Scene("bvp-detail-3-model", "Detailed methodology 3: the PINN model",
              "Page 3 of the detailed methodology: points, input map, network and start profile; the "
              "boundary layer that builds in all twelve conditions in a fixed order; derivatives, residual "
              "rows, residual scales and the loss.")
    s.group(46, 24, 1108, 136, "8 · Network")
    row(s, 46, 92, [
        ("pts", "blue", 23, "Points", [
            "*η* = 20(e^{5*s*} − 1)/(e^{5} − 1)", "*s*: one random point per cell, by seed",
            "2 000 training, 1 000 monitor"], 254),
        ("map", "blue", 24, "Input map", [
            "*x* = 2 ln(1 + *η*/0.1)/ln 201 − 1", "spreads the wall layer", "B1: one map per window"], 232),
        ("mlp", "blue", 25, "Network", [
            "*x* → 4 tanh layers of 40 → 5", "float64; weights from the seed", "5 205; B1: 4 networks, 20 820"], 212),
        ("start", "blue", 26, "Start profile", [
            "*N* = network + start; last layer zero at start",
            "*f* = 0.0205 + 0.625(1 − e^{−*η*}),  *g* = 0.1875e^{−*η*}",
            "*θ* = 0.3e^{−*η*},  *φ* = −0.9e^{−*η*},  *χ* = e^{−*η*}"], None)])
    s.arrow([(985, 138), (985, 170), (300, 170), (300, 214)])

    s.group(46, 192, 1108, 220, "9 · Exact BCs")
    s.box("rule", 66, 214, 510, 76, "cyan", 27, "Correction rule", [
        "*u* = *N* + Σ_{*j*} *ψ*_{*j*}(*η*)(*t*_{*j*} − *C*_{*j*}[*N*]),    *C*_{*i*}[*ψ*_{*k*}] = *δ*_{*ik*}",
        "shapes *d*^{*n*}e^{−*d*/0.5},  *d* = *η* or 20 − *η*; kept values stay free"], size=12)
    s.box("chain", 600, 214, 534, 76, "cyan", 28, "Wall temperature first", [
        "*θ*_{0} = *N*_{*θ*}(0) kept;   B4: *θ*′(0) = −(1 − *θ*_{0}) − *Q*_{*w*}",
        "*Q*_{*w*} = (1 − *θ*_{0})(0.2 + *A*_{*w*})(0.04 + *A*_{*w*}^{2}),  *A*_{*w*} = 1 − 0.8*θ*_{0}"], size=12)
    s.arrow([(576, 252), (600, 252)])
    s.arrow([(867, 290), (867, 302), (191, 302), (191, 314)])
    row(s, 314, 76, [
        ("b52", "cyan", 29, "B5, then B2", ["*φ*′(0) = −3*θ*′(0)", "*f*(0) = *φ*′(0)/44"], None),
        ("bf", "cyan", 30, "Build *f*", ["B1: 1.5*f*′(0) − 0.1*f*″(0) = 1", "B7, B8: *f*′(20) = *f*″(20) = 0"], None),
        ("bfar", "cyan", 31, "Far *θ* and *φ*", ["*θ*(20), *φ*(20) kept; *f*(20) from *f*", "B10, B11 set *θ*′(20), *φ*′(20)"], None),
        ("bgc", "cyan", 32, "*g* and *χ*", ["B3: *g*(0) = −0.3*f*″(0);  B9: *g*(20) = 0", "B6: *χ*(0) = 1;  B12: *χ*(20) = 0"], None)])
    s.arrow([(1009, 390), (1009, 428), (260, 428), (260, 466)])

    s.group(46, 444, 1108, 136, "10 · Residuals")
    row(s, 466, 92, [
        ("jets", "purple", 33, "Taylor jets", [
            "orders 0 to 4 in one forward pass", "linear layer: *W* on every order",
            "tanh: chain rule to order 4"], 220),
        ("rows", "purple", 34, "Residual rows", [
            "each *R*_{*k*} over its top coefficient:", "1.5, 1.25, (1 + 0.5*A*^{3})/8.8,",
            "1/8.8, 1"], 226),
        ("scale", "purple", 35, "Residual scale *s*_{*k*}(*η*)", [
            "log: (*η* + 0.2)^{*n*}, *n* = 4, 2, 2, 2, 2",
            "balanced: *q*^{4}/(1 + 3.33*q*^{2}) for R14,",
            "*q*^{2}/(1 + 0.4*q*^{2}) for R15, *q*^{2} for the rest"], 300),
        ("loss", "green", 36, "Loss", [
            "*J* = mean over points of Σ_{*k*} (*s*_{*k*}*R*_{*k*})^{2}", "plus the interface term (B1)",
            "or the replay term (B2, B3)"], None)])
    s.arrow([(1022, 558), (1022, 594), (260, 594), (260, 638)])

    s.group(46, 616, 1108, 216, "One pass")
    row(s, 638, 60, [
        ("f1", "gray", None, "Training points", ["*η* in [0, 20), fixed by the seed"], None),
        ("f2", "gray", None, "Network + start", ["raw *N* and its jets"], None),
        ("f3", "gray", None, "End values", ["*N* at 0 and 20, orders 0 to 2"], None),
        ("f4", "gray", None, "Corrections", ["misses in the order 28 to 32"], None)])
    s.arrow([(1009, 698), (1009, 718), (236, 718), (236, 740)])
    row(s, 740, 60, [
        ("f5", "gray", None, "Built fields", ["*f* to *f*^{(4)}; *g*, *θ*, *φ*, *χ* to second order"], None),
        ("f6", "gray", None, "Residual rows", ["R14 to R18, scaled"], None),
        ("f7", "gray", None, "Scalar loss", ["*J*, then backward to the weights"], None)])
    page_label(s, 3, "the PINN model")
    return s


def detail_training():
    s = Scene("bvp-detail-4-training", "Detailed methodology 4: training one run",
              "Page 4 of the detailed methodology: the four arms, the Adam stage with gradient-norm "
              "weights, the refine chain of L-BFGS and Levenberg-Marquardt with frozen weights and "
              "rollback, the reference-free self check and the saved run folder.")
    s.group(46, 24, 1108, 120, "11 · Arms")
    row(s, 46, 76, [
        ("b0", "green", None, "B0 · one network", ["one network on [0, 20]", "one stage"], None),
        ("b1", "green", None, "B1 · window networks", ["4 networks on 0, 0.5, 2, 6, 20", "+ jumps of all 12 states at edges"], None),
        ("b2", "green", None, "B2 · physics replay", ["one network, windows added outward", "old windows keep their residual"], None),
        ("b3", "green", None, "B3 · self replay", ["as B2; old windows held to the", "network's own frozen outputs"], None)],
        arrows=False)
    s.arrow([(260, 122), (260, 198)])

    s.group(46, 176, 1108, 284, "12 · Adam")
    row(s, 198, 92, [
        ("plan", "green", 37, "Stage plan", [
            "B0, B1: one stage", "B2, B3: 4 stages, one per window", "stage *k*: residual on window *k*"], 210),
        ("adam", "green", 38, "Adam", [
            "rate 10^{−3} → 10^{−4}, exponential", "20 000 steps in total,", "split evenly over the stages"], 216),
        ("wts", "green", 39, "Loss weights", [
            "every 1 000 steps: *λ*_{*i*} ← 0.9*λ*_{*i*} + 0.1Σ_{*j*}*G*_{*j*}/*G*_{*i*}",
            "*G*_{*i*} = ‖∇*J*_{*i*}‖ over the weights; cap 1 000",
            "B0, B2, B3: one term, *λ* = 1"], 320),
        ("log", "green", 40, "Log and monitor", [
            "every 100 steps: each *R*, *B*,", "weight and monitor loss", "monitor points: no gradient"], None)])
    s.diamond("fin", 1009, 342, 210, 64, "Loss finite?", ["every step"])
    s.arrow([(1009, 290), (1009, 310)])
    s.box("ckpt", 600, 304, 280, 76, "green", 41, "Stage checkpoint", [
        "state after each stage: stage*k*.pt", "used later for the after-Adam test"], size=12)
    s.arrow([(904, 342), (880, 342)])
    s.label("YES", 892, 334, bold=True)
    s.box("halt", 884, 392, 250, 52, "red", None, "Stop and save", ["recorded as a result, never re-run"], size=12)
    s.arrow([(1009, 374), (1009, 392)])
    s.label("NO", 1019, 388, anchor="start", bold=True)
    s.arrow([(600, 342), (408, 342), (408, 290)], dashed=True, color=GROUP)
    s.label("next stage (B2, B3)", 504, 336, color=GROUP, bold=True)
    s.arrow([(740, 380), (740, 476), (260, 476), (260, 514)])
    s.label("after the last stage", 500, 472)

    s.group(46, 492, 1108, 340, "13 · Refine")
    row(s, 514, 92, [
        ("lbfgs", "green", 42, "L-BFGS, weights frozen", [
            "log scale, 5 000 iterations", "history 50, strong Wolfe search", "≤ 1.25 loss evaluations each"], 250),
        ("lm", "green", 43, "Levenberg-Marquardt", [
            "balanced scale, 260 steps", "(*K*^{T}*K* + *μI*)*h* = −*K*^{T}*r*,  *K* = ∂*r*/∂*w*",
            "one block per network; Woodbury for B1"], 330),
        ("mu", "green", 44, "Damping", [
            "*ρ* = (*J* − *J*_{new})/(*h*^{T}(*μh* − *K*^{T}*r*))",
            "*ρ* > 0: keep, *μ* ← *μ* max(1/3, 1 − (2*ρ* − 1)^{3})",
            "else *μ* ← *νμ*, *ν* ← 2*ν*;  start *μ* = 10^{−3} max diag"], None)])
    s.diamond("mon", 1009, 668, 230, 72, "Monitor loss lower?", ["after each refine stage"])
    s.arrow([(1009, 606), (1009, 632)])
    s.box("roll", 620, 642, 250, 52, "red", None, "Roll back that stage", ["its start state is restored"], size=12)
    s.arrow([(894, 668), (870, 668)])
    s.label("NO", 882, 660, bold=True)
    s.arrow([(1009, 704), (1009, 730)])
    s.label("YES", 1019, 722, anchor="start", bold=True)
    s.box("self", 600, 730, 534, 76, "blue", 45, "Self check, no reference", [
        "wall values; *m*, *m*_{p}; max |B_{*i*}|; share of points with |*R*| > 10^{−3}",
        "tail: *θ* ≈ *C*_{1} + *C*_{2}*q*^{−*m*} on [10, 20], tail share = |*C*_{1}|/max *θ*"], size=12)
    s.box("save", 66, 730, 460, 76, "gray", 46, "Run folder, named by the config hash", [
        "config, history, model.pt, stage*k*.pt, points", "meta: versions, device, GPU, seconds; written last"], size=12)
    s.arrow([(600, 768), (526, 768)])
    page_label(s, 4, "training one run")
    return s


def detail_evaluation():
    s = Scene("bvp-detail-5-evaluation", "Detailed methodology 5: acceptance and evaluation",
              "Page 5 of the detailed methodology: the acceptance rule that judges each run without the "
              "reference, the test of every run against reference A on the same grid, and the report.")
    s.group(46, 24, 1108, 204, "14 · Acceptance")
    row(s, 46, 76, [
        ("newton", "blue", 47, "Newton-step estimate", [
            "PINN states on 3 201 nodes → C++ engine", "one Newton step: *δz* ≈ PINN − solution"], None),
        ("score", "blue", 48, "Score", [
            "max |*δz*(0)|/|*z*(0)| over", "*f*″, *θ*, *θ*′, *φ*′ at the wall"], None),
        ("rule", "blue", 49, "Rule, set before the runs", [
            "finished;  *m* > 0 and *m*_{p} > 0;  tail ≤ 0.05", "max |B_{*i*}| ≤ 10^{−8};  score ≤ 10^{−3}"], None)])
    s.diamond("ok", 600, 172, 200, 64, "All hold?", ["each run"])
    s.arrow([(964, 122), (964, 132), (600, 132), (600, 140)])
    s.box("acc", 66, 142, 334, 60, "green", None, "Accepted", ["verdict written to selection.json"], size=12)
    s.arrow([(500, 172), (400, 172)])
    s.label("YES", 450, 165, bold=True)
    s.box("rej", 800, 142, 334, 60, "red", None, "Rejected or undecided", [
        "stays in every table; a line in failures.md", "never re-run for a better result"], size=12)
    s.arrow([(700, 172), (800, 172)])
    s.label("NO", 750, 165, bold=True)
    s.arrow([(600, 204), (600, 252), (300, 252), (300, 298)])
    s.label("every run, after all 20", 450, 247)

    s.group(46, 276, 1108, 240, "15 · Test")
    row(s, 298, 76, [
        ("load", "gray", 50, "Load the reference", ["hash check; A at *L* = 20, G3, *m* > 0", "run *L* must equal reference *L*"], None),
        ("grid", "gray", 51, "Same grid", ["the PINN on the 4 001 reference points", "17 curves: *z* and *H*"], None),
        ("l2", "gray", 52, "Field errors", ["(∫Δ*u*^{2}d*η*/∫*u*_{ref}^{2}d*η*)^{1/2}, trapezoid", "and max |Δ*u*|, per curve"], None),
        ("wallv", "gray", 53, "Wall values", ["*f*″, *θ*, *θ*′, *φ*, *φ*′, *g*′, *χ*′ at 0", "relative error; largest per run"], None)])
    s.arrow([(1009, 374), (1009, 386), (191, 386), (191, 414)])
    row(s, 414, 76, [
        ("rb", "gray", 54, "Equations, conditions", ["mean *R*_{*k*}^{2} on the grid; each |B_{*i*}|", "estimate against the true error"], None),
        ("near", "gray", 55, "Nearest branch", ["A or B by the *θ* curve", "none if not finite"], None),
        ("stage", "gray", 56, "Stages", ["error per window after each stage", "and after Adam, before refine"], None),
        ("time", "gray", 57, "solve_bvp timing", ["tol 10^{−3} to 10^{−8}, 5 repeats", "time to reach each arm's error"], None)])
    s.arrow([(1009, 490), (1009, 532), (191, 532), (191, 602)])

    s.group(46, 548, 1108, 284, "16 · Report")
    s.diamond("g6", 191, 640, 230, 76, "All 5 paired seeds?", ["rule G6, every claim"])
    s.box("claim", 340, 602, 250, 76, "orange", None, "Claim", ["arm X beats arm Y,", "with figure and run IDs"], size=12)
    s.arrow([(306, 640), (340, 640)])
    s.label("YES", 323, 632, bold=True)
    s.box("none", 66, 716, 250, 52, "red", None, "No consistent effect", ["reported as such"], size=12)
    s.arrow([(191, 678), (191, 716)])
    s.label("NO", 201, 700, anchor="start", bold=True)
    s.box("tabs", 614, 602, 520, 76, "orange", 58, "Tables", [
        "TB2 wall values;  TB3 accuracy after Adam and final, paired seeds",
        "TX1 cost;  summary.csv, failures.md, settings.json"], size=12, thick=True)
    s.box("figs", 614, 716, 520, 76, "orange", 59, "Figures", [
        "FB1 profiles, FB2 pointwise errors, FB3 *R* and *B* per arm",
        "FB4 training curves, FB5 retention per window, FX1 error against time"], size=12, thick=True)
    s.arrow([(590, 640), (614, 640)])
    s.arrow([(874, 678), (874, 716)])
    page_label(s, 5, "acceptance and evaluation")
    return s


def detail_run():
    s = Scene("bvp-detail-6-run", "Detailed methodology 6: the main run on Colab",
              "Page 6 of the detailed methodology: the Colab notebook and tools/main_run.py, which run the "
              "steps of pages 2 to 5 in order, keep everything in Google Drive and resume after a disconnect.")
    s.group(46, 24, 1108, 120, "17 · Notebook")
    row(s, 46, 76, [
        ("set", "peach", 60, "Settings", ["one cell: Drive folder, branch, device,", "arms, seeds, training settings"], None),
        ("gpu", "peach", 61, "GPU and Drive", ["nvidia-smi if present; mount Drive", "make the results folder"], None),
        ("code", "peach", 62, "Code", ["clone, fetch the branch; the commit", "is pinned by the first session"], None),
        ("pkgs", "peach", 63, "Packages", ["Python 3.12.13, versions of uv.lock", "torch 2.15.0: CUDA 13.2 or +cpu"], None)])
    s.arrow([(1009, 122), (1009, 152), (260, 152), (260, 198)])

    s.group(46, 176, 1108, 488, "18 · Main run")
    s.box("pin", 66, 198, 250, 76, "peach", 64, "Pins", ["first start: commit, settings hash", "settings into configs/pinn.json"], size=12)
    s.diamond("same", 456, 236, 230, 72, "Same code, settings?", ["as the first start"])
    s.arrow([(316, 236), (341, 236)])
    s.box("stopc", 614, 198, 250, 76, "red", None, "Stop", ["use the pinned commit and settings,", "or a new Drive folder"], size=12)
    s.arrow([(571, 236), (614, 236)])
    s.label("NO", 592, 228, bold=True)
    s.box("dev", 884, 198, 250, 76, "peach", 65, "Device", ["GPU if PyTorch sees one, else CPU", "runs at once: 1 on GPU, CPUs on CPU"], size=12)
    s.arrow([(456, 272), (456, 288), (1009, 288), (1009, 274)])
    s.label("YES", 466, 285, anchor="start", bold=True)
    s.arrow([(1134, 236), (1144, 236), (1144, 304), (191, 304), (191, 320)])
    s.diamond("done", 191, 352, 230, 64, "Step done before?", ["steps 66 to 69"])
    s.box("skip", 340, 326, 300, 52, "gray", None, "Skip it", ["the reference is restored from Drive"], size=12)
    s.arrow([(306, 352), (340, 352)])
    s.label("YES", 323, 344, bold=True)
    s.arrow([(191, 384), (191, 420)])
    s.label("NO", 201, 404, anchor="start", bold=True)
    row(s, 420, 92, [
        ("tests", "cyan", 66, "Tests", ["pytest, 64 tests", "record check", "once per folder"], None),
        ("refst", "cyan", 67, "Reference", ["steps 6 to 22 from scratch", "stop unless A is a valid target", "copied to Drive"], None),
        ("dry", "cyan", 68, "Dry run", ["all arms, tiny settings,", "on this device, then evaluated:", "the whole chain in a minute"], None),
        ("tim", "cyan", 69, "Timing", ["Adam and LM step measured here", "prints the campaign estimate", "once per device"], None)])
    s.arrow([(1009, 512), (1009, 524), (191, 524), (191, 548)])
    row(s, 548, 92, [
        ("camp", "green", 70, "Campaign", ["steps 23 to 49 per run, 4 arms × 5 seeds", "run folders in Drive; skips finished runs",
                                           "judges runs that lost their verdict"], 400),
        ("eval", "gray", 71, "Evaluate", ["steps 50 to 59", "results in Drive", "rebuilt every start"], None),
        ("pack", "orange", 72, "Package", ["configs, logs, environment", "README of the folder", "rebuilt every start"], None)])

    s.group(46, 696, 1108, 136, "19 · Restarts")
    row(s, 718, 92, [
        ("fail", "red", None, "A step fails", ["the run stops with the step name", "and the last 25 lines of its log;", "logs/<step>.log keeps all"], None),
        ("disc", "gray", None, "Colab disconnects", ["Run all again: finished steps and", "runs are skipped; the run in", "progress starts again"], None),
        ("atom", "gray", None, "Safe files", ["meta.json is written last and whole:", "it marks a run finished;", "selection.json marks it judged"], None),
        ("stopcell", "gray", None, "Cell stopped", ["the whole process group stops,", "so no run keeps going", "in the background"], None)],
        arrows=False)
    page_label(s, 6, "the main run")
    return s


DETAIL_PAGES = (detail_problem, detail_reference, detail_model, detail_training, detail_evaluation, detail_run)


def compact():
    """The six detailed pages on one page: the reduced problem, then 13 steps."""
    s = Scene("bvp-methodology-compact", "BVP PINN compact methodology",
              "Compact methodology on one page: the reduced Eqs. 14 to 18 and B1 to B12 with the locked "
              "values put in, the classical reference for checking, one PINN run per arm and seed with all "
              "12 conditions exact, the acceptance rule without the reference, the test and the report.")
    s.group(46, 24, 1108, 212, "1 · Fixed problem")
    row(s, 46, 168, [
        ("eqs", "purple", None, "Reduced equations,  *q* = *η* + 0.2,  *A* = 1 − 0.8*θ*", [
            "R14:  1.5(*f*^{(4)} + 2*f*‴/*q* − *f*″/*q*^{2} + *f*′/*q*^{3}) + 0.2(*ff*‴ − *f*′*f*″)/*q* + 0.2(*ff*″ − *f*′^{2})/*q*^{2}",
            "− 0.2*ff*′/*q*^{3} − 5(*f*″ + *f*′/*q*) − 0.5(*g*″ + *g*′/*q*) − 0.4(*θ*′ − 3*θ*/*q*)/*q*^{4} = 0",
            "R15:  1.25(*g*″ + *g*′/*q*) − 0.25(*f*″ + *f*′/*q* + 2*g*) − 0.2(*f*′*g* − *fg*′)/*q* = 0",
            "8.8 R16:  (1 + 0.5*A*^{3})(*θ*″ + *θ*′/*q*) + (0.3 − 1.2*A*^{2})*θ*′^{2} + 0.1*θ*′*φ*′ + 1.76*fθ*′/*q*",
            "+ 0.2(*θ* − 0.1)(0.2*f*(1 − 2/*q*^{2}) − 2*f*′)/*q*^{4} = 0",
            "8.8 R17:  *φ*″ + *φ*′/*q* + 3(*θ*″ + *θ*′/*q*) + 1.76*fφ*′/*q* = 0",
            "R18:  *χ*″ + *χ*′/*q* + 0.2*fφ*/*q* + (5/22)(*χφ*″ + *χ*′*φ*′) = 0"], 700),
        ("bcs", "cyan", None, "Conditions, all 12 exact in the PINN", [
            "*η* = 0:  1.5*f*′ = 1 + 0.1*f*″,  *f* = *φ*′/44,  *g* = −0.3*f*″",
            "−*θ*′ = 0.998 − *θ* + 1.25(1 − 0.8*θ*)^{4}",
            "*φ*′ = −3*θ*′,  *χ* = 1",
            "*η* = 20:  *f*′ = *f*″ = *g* = *χ* = 0",
            "*θ*′ = −*mθ*/20.2,  *φ*′ = −(*m*_{p}*φ* − 3*mθ*)/20.2",
            "*m* = 1.76*f*/(1 + 0.5*A*^{3}),  *m*_{p} = 1.76*f*",
            "22 locked values;  *δ*^{∗} = 0;  *L* = 20"], None)], arrows=False)
    s.arrow([(300, 214), (300, 298)])

    s.group(46, 276, 1108, 120, "2 · Reference")
    row(s, 298, 76, [
        ("solve", "cyan", 1, "Solve the reference", [
            "solve_bvp on 12 states, *MH* = −*r*_{0}", "48 starts at *L* = 10; tol 10^{−5} → 10^{−8}; *L* to 160"], None),
        ("check", "cyan", 2, "Check it", [
            "V7 to V12: conditions, core then *χ*, RK, slope", "C++ box scheme, branch search, *L* error bars"], None),
        ("refA", "orange", 3, "Reference A, *L* = 20", [
            "*θ*(0) = 0.25019,  *f*″(0) = −4.20330,  *m* = 0.239", "4 001 points; check only, used in step 11"], None)])
    s.arrow([(964, 374), (964, 412), (250, 412), (250, 458)])
    s.label("then train", 600, 408)

    s.group(46, 436, 1108, 216, "3 · PINN")
    row(s, 458, 76, [
        ("arms", "green", 4, "Arms", ["B0 one network; B1 4 windows", "B2, B3 staged, with replay"], None),
        ("net", "blue", 5, "Network", ["2 000 wall points, log map", "4 × 40 tanh + start profile"], None),
        ("exact", "cyan", 6, "Exact conditions", [
            "*u* = *N* + Σ_{*j*}*ψ*_{*j*}(*t*_{*j*} − *C*_{*j*}[*N*])", "B4, B5, B2, *f*, B10, B11, *g*, *χ*"], None),
        ("loss", "purple", 7, "Loss", [
            "*J* = mean Σ_{*k*}(*s*_{*k*}*R*_{*k*})^{2}, Taylor jets", "*s*: log (Adam, L-BFGS), balanced (LM)"], None)])
    s.arrow([(1009, 534), (1009, 544), (196, 544), (196, 554)])
    row(s, 554, 76, [
        ("adam", "green", 8, "Adam", ["20 000 steps, rate 10^{−3} → 10^{−4}", "gradient-norm weights, cap 1 000"], 260),
        ("refine", "green", 9, "Refine, weights frozen", [
            "L-BFGS 5 000 (log), then LM 260 (balanced)",
            "(*K*^{T}*K* + *μI*)*h* = −*K*^{T}*r*;  kept only if better"], 330),
        ("accept", "blue", 10, "Accept or reject, no reference", [
            "Newton-step score ≤ 10^{−3};  *m*, *m*_{p} > 0",
            "tail share ≤ 0.05;  max |B_{*i*}| ≤ 10^{−8};  rejects stay"], None)])
    s.arrow([(919, 630), (919, 668), (206, 668), (206, 714)])
    s.label("after all 20 runs", 929, 646, anchor="start")

    s.group(46, 692, 1108, 130, "4 · Report")
    s.box("test", 66, 714, 280, 76, "gray", 11, "Test against A", [
        "rel. *L*_{2}, wall values, *R*, *B*", "per window, after Adam; cost"], size=12)
    s.diamond("g6", 446, 752, 160, 72, "All 5 seeds?", ["rule G6"])
    s.arrow([(346, 752), (366, 752)])
    s.box("report", 556, 714, 270, 76, "orange", 12, "Report", [
        "TB2, TB3, TX1; FB1 to FB5, FX1", "and every failure with its cause"], size=12, thick=True)
    s.arrow([(526, 752), (556, 752)])
    s.label("YES", 541, 744, bold=True)
    s.arrow([(446, 788), (446, 804), (691, 804), (691, 790)])
    s.label("NO: no consistent effect", 568, 800)
    s.box("colab", 850, 714, 284, 76, "peach", 13, "Colab main run", [
        "tests, reference, dry run, timing,", "campaign, evaluation; resumes in Drive"], size=12)
    return s


def overview():
    """One page between the compact and the detailed version: every training step, no equations."""
    s = Scene("bvp-methodology-overview", "BVP PINN methodology overview",
              "Methodology overview on one page: the fixed problem, the classical reference used only for "
              "testing, the PINN model with all 12 conditions built in, the four arms and the training chain "
              "of each run, acceptance without the reference, the test against reference A and the main run "
              "on Colab. Eqs. 14 to 18 and B1 to B12 are used as given and are not repeated here.")

    # top: the fixed problem
    s.group(40, 20, 1120, 110, "1 · Fixed problem")
    row(s, 40, 72, [
        ("case", "peach", 1, "Fixed case", ["22 parameter values, locked", "Eqs. 14 to 18, B1 to B12 as given"], None),
        ("fields", "peach", 2, "Unknowns", ["five fields *f*, *g*, *θ*, *φ*, *χ*", "each a function of *η* only"], None),
        ("domain", "peach", 3, "Domain 0 to *L* = 20", ["wall at *η* = 0, far end at *L* = 20",
                                                        "*θ*, *φ*: asymptotic far conditions"], None),
        ("code", "peach", 4, "Shared equation code", ["written once, checked with SymPy",
                                                      "used by the reference and the PINN"], None)],
        x0=56, x1=1144, arrows=False)
    s.arrow([(230, 112), (230, 178)])
    s.arrow([(480, 112), (480, 178)])

    # left lane: the reference, for testing only, and the main run
    s.group(40, 158, 232, 332, "2 · Reference")
    s.box("solve", 56, 178, 200, 86, "cyan", 5, "solve_bvp", [
        "as 12 first-order ODEs", "tolerance down to 10^{−8}", "checked for *L* up to 160"], size=12)
    s.box("checks", 56, 282, 200, 86, "cyan", 6, "Cross-checks", [
        "Runge-Kutta shooting", "and a C++ box scheme", "agree to about 10^{−10}"], size=12)
    s.box("refA", 56, 386, 200, 86, "orange", 7, "Reference A", [
        "one of two branches found,", "the one where *θ*, *φ* decay", "used only for testing"], size=12)
    s.arrow([(156, 264), (156, 282)])
    s.arrow([(156, 368), (156, 386)])
    s.arrow([(256, 429), (284, 429), (284, 720)])

    s.group(40, 518, 232, 154, "7 · Main run")
    s.box("colab", 56, 538, 200, 116, "peach", 21, "Colab notebook", [
        "tests, reference, dry run,", "timing, 20 training runs,", "evaluation; saved to Drive,",
        "resumes after a disconnect"], size=12)

    # right lane: the PINN
    s.group(296, 158, 864, 124, "3 · PINN model")
    row(s, 178, 86, [
        ("points", "blue", 8, "Training points", ["2 000 values of *η* in [0, 20],", "denser near the wall",
                                                  "+ 1 000 more, only to monitor"], None),
        ("net", "blue", 9, "Network", ["one input *η*, five outputs", "*η* log-scaled; 4 tanh layers of 40",
                                       "starts from a smooth guess"], None),
        ("exact", "cyan", 10, "Exact conditions", ["B1 to B12 built into the output", "exact for any weights",
                                                   "(TFC layer)"], None),
        ("loss", "purple", 11, "Physics loss", ["residuals of Eqs. 14 to 18", "derivatives by Taylor-mode AD",
                                                "mean of the scaled squares"], None)],
        x0=312, x1=1144)
    s.arrow([(1049, 264), (1049, 290), (520, 290), (520, 330)])

    s.group(296, 310, 864, 214, "4 · Train each run")
    row(s, 330, 86, [
        ("arms", "green", 12, "Four arms × 5 seeds", [
            "B0  one network, whole domain", "B1  four window networks + continuity",
            "B2, B3  window by window; physics or self replay"], 300),
        ("adam", "green", 13, "Adam", ["20 000 steps, log residual scale", "learning rate 10^{−3} → 10^{−4}",
                                       "stops if the loss is not finite"], 250),
        ("lbfgs", "green", 14, "L-BFGS", ["5 000 iterations", "log residual scale",
                                          "all points, same for every arm"], None)],
        x0=312, x1=1144)
    s.arrow([(1027, 416), (1027, 425), (442, 425), (442, 434)])
    s.box("lm", 312, 434, 260, 72, "green", 15, "Levenberg-Marquardt", [
        "260 damped Gauss-Newton steps", "balanced residual scale"], size=12)
    s.diamond("kept", 720, 470, 240, 72, "Monitor loss lower?", ["after each refine stage"])
    s.arrow([(572, 470), (600, 470)])
    s.box("roll", 868, 444, 200, 52, "red", None, "Undo that stage", ["weights from before it"], size=12)
    s.arrow([(840, 470), (868, 470)])
    s.label("NO", 854, 463, bold=True)
    s.arrow([(720, 506), (720, 532), (470, 532), (470, 572)])
    s.label("YES", 728, 519, anchor="start", bold=True)

    s.group(296, 552, 864, 120, "5 · Acceptance")
    s.box("self", 312, 572, 200, 82, "blue", 16, "Self check", ["*θ*, *φ* decay at the far end", "no constant offset in *θ*"],
          size=12)
    s.box("newton", 539, 572, 230, 82, "blue", 17, "Newton-step estimate", [
        "one Newton step of the C++ solver", "estimated wall error ≤ 10^{−3}"], size=12)
    s.arrow([(512, 613), (539, 613)])
    s.diamond("rule", 881, 613, 170, 76, "All hold?", ["no reference used"])
    s.arrow([(769, 613), (796, 613)])
    s.box("acc", 994, 572, 150, 30, "green", None, "Accepted")
    s.box("rej", 994, 608, 150, 46, "red", None, "Rejected", ["still in every table"], size=12)
    s.arrow([(966, 613), (980, 613), (980, 587), (994, 587)])
    s.arrow([(966, 613), (980, 613), (980, 631), (994, 631)])
    s.arrow([(1144, 587), (1152, 587), (1152, 686), (318, 686), (318, 720)])
    s.arrow([(1144, 631), (1152, 631), (1152, 686), (318, 686), (318, 720)])
    s.label("every run, after all 20", 735, 682)

    # bottom: test and report
    s.group(40, 700, 1120, 120, "6 · Test and report")
    s.box("test", 56, 720, 284, 72, "gray", 18, "Test against A", [
        "at the reference's 4 001 points", "errors: fields, wall values, residuals"], size=12)
    s.box("keep", 364, 720, 236, 72, "gray", 19, "Retention and cost", [
        "error per window, after Adam and final", "cost against solve_bvp at equal error"], size=12)
    s.arrow([(340, 756), (364, 756)])
    s.diamond("g6", 729, 756, 210, 72, "Same in all 5 seeds?", ["needed for any claim"])
    s.arrow([(600, 756), (624, 756)])
    s.box("report", 864, 720, 272, 72, "orange", 20, "Report", ["tables and figures", "every failure with its cause"],
          size=12, thick=True)
    s.arrow([(834, 756), (864, 756)])
    s.label("YES", 849, 748, bold=True)
    s.arrow([(729, 792), (729, 808), (1000, 808), (1000, 792)])
    s.label("NO: no consistent effect", 864, 804)
    s.label("Settings as of 27 November 2026; the training budgets are pilot values.", 1144, 838, anchor="end", size=10)
    return s

# ---------------------------------------------------------------- two pages: equations, then answers
#
# Not a diagram: page 1 holds every value and equation the run uses (reduced forms with the locked values
# put in, the exact-condition layer, the loss, the three optimizers, acceptance and the test); page 2
# answers the questions behind them in short plain text, with a glossary. Same fonts and colours as the
# figures. The build stops if a page spills onto a third sheet, a glyph is missing or the text breaks
# the writing rule.

def rich(markup):
    """Markup as HTML: **bold**, *italic*, _{sub} and ^{sup} as in the figures. Text starting with < is HTML."""
    if markup.startswith("<"):
        return markup
    out = []
    for k, part in enumerate(re.split(r"\*\*(.+?)\*\*", markup)):
        html_part = ""
        for text, italic, shift in parse(part):
            h = escape(text)
            if italic:
                h = f"<i>{h}</i>"
            if shift:
                h = f"<sub>{h}</sub>" if shift == 1 else f"<sup>{h}</sup>"
            html_part += h
        out.append(f"<b>{html_part}</b>" if k % 2 else html_part)
    return "".join(out)


def cells(items, cols):
    return f'<div class="cells" style="grid-template-columns:repeat({cols},1fr)">' + "".join(
        f"<span>{rich(item)}</span>" for item in items) + "</div>"


def panel(title, tone, rows):
    """A titled box of (tag, markup) rows. The title has no Greek letters: it is set in capitals."""
    fill, stroke, _ = TONES[tone]
    body = "".join(f'<div class="eq"><span class="tag">{rich(tag)}</span><span>{rich(markup)}</span></div>'
                   for tag, markup in rows)
    return (f'<section class="panel" style="background:{fill};border-color:{stroke}">'
            f'<h2>{escape(title.upper())}</h2>{body}</section>')


def answer(number, question, tone, items):
    _, stroke, badge = TONES[tone]
    lis = "".join(f"<li>{rich(item)}</li>" for item in items)
    return (f'<section class="qa" style="border-color:{stroke}">'
            f'<h3><span class="badge" style="background:{badge}">{number}</span><span>{rich(question)}</span></h3>'
            f'<ul>{lis}</ul></section>')


def explained():
    name = "bvp-methodology-explained"
    title = "BVP PINN: equations and how the training works"
    caption = ("Two pages. Page 1: the 22 values, the reduced Eqs. 14 to 18 and B1 to B12, the points and the "
               "network input, the exact-condition layer, the loss, Adam, L-BFGS and Levenberg-Marquardt, "
               "acceptance and the test. Page 2: short direct answers and a glossary.")

    values = ["*Δ* = 0.5", "*B* = 0.5", "Da = 0.2", "*κ* = 0.2", "*δ*^{∗} = 0", "*θ*_{w} = 0.2", "*λ*_{m} = 0.5",
              "*β*_{m} = 0.2", "*ε* = 0.1", "*b* = 0.2", "Pr = 8.8", "Le = 1", "*N*_{1} = 0.1", "Bi = 1", "Rd = 1",
              "Nr = 0.5", "Nt = 0.3", "Nb = 0.1", "Lb = 1", "Pe = 2", "*ℓ* = 0.3", "*f*_{w} = 0.2"]
    gives = ["1 + *Δ* = 1.5", "1 + *Δ*/2 = 1.25", "*ΔB* = 0.25", "1/Da = 5", "2*β*_{m} = 0.4",
             "2*β*_{m}*λ*_{m} = 0.2", "Pr *κ* = 1.76", "Nt/Nb = 3", "Pe/Pr = 5/22", "*f*_{w}/(Pr Le) = 1/44",
             "3(*θ*_{w} − 1)Nr = −1.2", "Nr = 0.5,  *ε* = 0.1"]
    p = {}
    p["values"] = panel("1 · The 22 values, locked", "peach", [
        ("values", cells(values, 4)),
        ("put in", "*q* = *h* = *η* + 0.2   (*κ* = *b* = 0.2)"),
        ("", "*A* = 1 − 0.8*θ*   (*θ*_{w} − 1 = −0.8)"),
        ("", "*δ*^{∗} = 0: unsteady terms drop, equations steady"),
        ("gives", cells(gives, 2))])
    p["eqs"] = panel("2 · Eqs. 14 to 18, values put in", "purple", [
        ("R14", "1.5(*f*^{(4)} + 2*f*‴/*q* − *f*″/*q*^{2} + *f*′/*q*^{3}) + 0.2(*ff*‴ − *f*′*f*″)/*q*"),
        ("", "+ 0.2(*ff*″ − *f*′^{2})/*q*^{2} − 0.2*ff*′/*q*^{3} − 5(*f*″ + *f*′/*q*)"),
        ("", "− 0.5(*g*″ + *g*′/*q*) − 0.4(*θ*′ − 3*θ*/*q*)/*q*^{4} = 0"),
        ("R15", "1.25(*g*″ + *g*′/*q*) − 0.25(*f*″ + *f*′/*q* + 2*g*)"),
        ("", "− 0.2(*f*′*g* − *fg*′)/*q* = 0"),
        ("8.8 R16", "(1 + 0.5*A*^{3})(*θ*″ + *θ*′/*q*) + (0.3 − 1.2*A*^{2})*θ*′^{2}"),
        ("", "+ 0.1*θ*′*φ*′ + 1.76*fθ*′/*q*"),
        ("", "+ 0.2(*θ* − 0.1)(0.2*f*(1 − 2/*q*^{2}) − 2*f*′)/*q*^{4} = 0"),
        ("8.8 R17", "*φ*″ + *φ*′/*q* + 3(*θ*″ + *θ*′/*q*) + 1.76*fφ*′/*q* = 0"),
        ("R18", "*χ*″ + *χ*′/*q* + 0.2*fφ*/*q* + (5/22)(*χφ*″ + *χ*′*φ*′) = 0")])
    p["bcs"] = panel("3 · Boundary conditions B1 to B12", "cyan", [
        ("*η* = 0", "B1  1.5*f*′ = 1 + 0.1*f*″      B2  *f* = *φ*′/44"),
        ("", "B3  *g* = −0.3*f*″      B5  *φ*′ = −3*θ*′      B6  *χ* = 1"),
        ("", "B4  −*θ*′ = 0.998 − *θ* + 1.25(1 − 0.8*θ*)^{4}"),
        ("*η* = 20", "B7  *f*′ = 0     B8  *f*″ = 0     B9  *g* = 0     B12  *χ* = 0"),
        ("", "B10  *θ*′ = −*mθ*/20.2      B11  *φ*′ = −(*m*_{p}*φ* − 3*mθ*)/20.2"),
        ("", "*m* = 1.76*f*/(1 + 0.5*A*^{3}),   *m*_{p} = 1.76*f*,   20.2 = *L* + *κ*"),
        ("", "B10, B11: *θ*, *φ* → 0 at infinity, written for *L* = 20")])
    p["points"] = panel("4 · Points and network input", "blue", [
        ("why", "more points near the wall, where the fields change fastest"),
        ("step 1", "cut [0, 1] into *n* equal slices; one random number *s* in each"),
        ("step 2", "stretch each *s* into a position:   *η* = 20 (e^{5*s*} − 1)/(e^{5} − 1)"),
        ("", "*s* = 0 → *η* = 0;    *s* = 0.5 → *η* = 1.52;    *s* = 1 → *η* = 20"),
        ("", "half below *η* = 1.52, 31 % below 0.5;   the 5 is our setting"),
        ("sets", "*n* = 2 000 training points;    *n* = 1 000 monitor points"),
        ("batch", "all at once: 2 000 × 1 in, 2 000 × 5 out, every step"),
        ("input", "*x* = 2 ln(1 + *η*/0.1)/ln 201 − 1:   *η* in [0, 20] → *x* in [−1, 1]"),
        ("network", "*x* → 40 → 40 → 40 → 40 → 5,  tanh,  5 205 weights"),
        ("output", "*N* = network(*x*) + a fixed smooth start;  derivatives to order 4")])
    p["exact"] = panel("5 · Exact conditions (TFC layer)", "cyan", [
        ("*N*", "what the network outputs for a field; it misses the conditions"),
        ("*t*", "the number a condition asks for, e.g. 1 in *χ*(0) = 1"),
        ("*C*[*N*]", "what *N* gives for that condition, e.g. *N*_{*χ*}(0)"),
        ("*ψ*(*η*)", "a fixed shape: 1 at its own end, fading to 0 away from it"),
        ("*u*", "the field that is used:   *u* = *N* + Σ *ψ* × (*t* − *C*[*N*])"),
        ("", "one term per condition; (*t* − *C*[*N*]) is the miss"),
        ("example", "*χ* = *N*_{*χ*} + *ψ*_{0}(*η*)(1 − *N*_{*χ*}(0)) + *ψ*_{20}(*η*)(0 − *N*_{*χ*}(20))"),
        ("", "*ψ*_{0} ≈ e^{−*η*/0.5},   *ψ*_{20} ≈ e^{−(20 − *η*)/0.5}"),
        ("", "⇒  *χ*(0) = 1 (B6) and *χ*(20) = 0 (B12), whatever the weights"),
        ("order", "1 *θ*(0) from *N*, kept   2 B4 gives *θ*′(0)   3 B5 gives *φ*′(0)"),
        ("", "4 B2 gives *f*(0)   5 *f*: B1, B7, B8   6 *g*: B3, B9;  *χ*: B6, B12"),
        ("", "7 *θ*(20), *φ*(20) kept;  B10, B11 give *θ*′(20), *φ*′(20)"),
        ("check", "*θ*(0) = 0.25019 → *θ*′(0) = −1.25944 → *φ*′(0) = 3.77831"),
        ("", "→ *f*(0) = 0.08587;    every |B_{*i*}| ≈ 10^{−15}")])
    p["loss"] = panel("6 · Loss", "purple", [
        ("step 1", "put the built fields into Eq. *k*: what is left, *R*_{*k*}, is the error"),
        ("step 2", "divide by the coefficient of the highest derivative:"),
        ("", "*e*_{14} = *R*_{14}/1.5,   *e*_{15} = *R*_{15}/1.25,   *e*_{17} = 8.8*R*_{17}"),
        ("", "*e*_{16} = 8.8*R*_{16}/(1 + 0.5*A*^{3}),   *e*_{18} = *R*_{18}"),
        ("step 3", "times a fixed weight:  *s*_{14} = *q*^{4},  *s*_{15}, …, *s*_{18} = *q*^{2}   (log)"),
        ("", "it cancels the 1/*q*^{4} = 625 at the wall.  LM uses (balanced):"),
        ("", "*s*_{14} = *q*^{4}/(1 + 3.33*q*^{2}),   *s*_{15} = *q*^{2}/(1 + 0.4*q*^{2}),   rest *q*^{2}"),
        ("step 4", "square, add the five, average over the 2 000 points:"),
        ("", "**J** = mean of (*s*_{14}*e*_{14})^{2} + (*s*_{15}*e*_{15})^{2} + … + (*s*_{18}*e*_{18})^{2}"),
        ("", "no condition term: the 12 conditions are already exact"),
        ("arms", "B1: + *λ* (jumps of the 12 states at *η* = 0.5, 2, 6)^{2}"),
        ("", "B2: + *J* on earlier windows;    B3: + (*u* − old *u*)^{2} there"),
        ("monitor", "*J*_{mon}: the same *J* on the 1 000 monitor points")])
    p["opt"] = panel("7 · Optimizers, in this order", "green", [
        ("Adam", "20 000 steps (B2, B3: 4 × 5 000), log scale, rate 10^{−3} → 10^{−4}"),
        ("", "*g* = ∇_{*w*}*J*;    *m* ← 0.9*m* + 0.1*g*;    *v* ← 0.999*v* + 0.001*g*^{2}"),
        ("", "*w* ← *w* − rate × *m*/(√*v* + 10^{−8})    (*m*, *v* bias-corrected)"),
        ("L-BFGS", "5 000 iterations, log scale;    *w* ← *w* − *t H*∇*J*"),
        ("", "*H* ≈ (∇^{2}*J*)^{−1} from the last 50 steps;    *t*: line search"),
        ("LM", "260 steps, balanced scale;    *J* = *r*^{T}*r*"),
        ("", "*r*: the 10 000 scaled errors (2 000 points × 5 equations)"),
        ("", "*K* = ∂*r*/∂*w* (10 000 × 5 205);    (*K*^{T}*K* + *μI*)*h* = −*K*^{T}*r*"),
        ("", "*ρ* = real fall of *J* / predicted fall"),
        ("", "*ρ* > 0: take *h*, lower *μ*;    else: raise *μ* and solve again"),
        ("keep", "each refine stage kept only if *J*_{mon} fell")])
    p["accept"] = panel("8 · Acceptance, no reference", "blue", [
        ("decay", "*m* = 1.76*f*(20)/(1 + 0.5*A*(20)^{3}) > 0,    *m*_{p} = 1.76*f*(20) > 0"),
        ("tail", "fit *θ* ≈ *C*_{1} + *C*_{2}*q*^{−*m*} on [10, 20];    |*C*_{1}|/max *θ* ≤ 0.05"),
        ("BCs", "max |B_{*i*}| ≤ 10^{−8}"),
        ("estimate", "*z*: the PINN's 12 states on 3 201 nodes;   *F*: C++ box scheme"),
        ("", "(∂*F*/∂*z*) *δz* = *F*(*z*),    *δz* ≈ *z* − *z*_{exact}"),
        ("score", "max |*δz*(0)|/|*z*(0)| over *f*″, *θ*, *θ*′, *φ*′   ≤ 10^{−3}"),
        ("verdict", "all hold: accepted;   else rejected, kept in every table")])
    p["test"] = panel("9 · Test against reference A", "gray", [
        ("fields", "*e*_{L2} = [∫ (*u* − *u*_{ref})^{2} d*η* / ∫ *u*_{ref}^{2} d*η*]^{1/2} over [0, 20]"),
        ("", "*e*_{max} = max |*u* − *u*_{ref}|;   4 001 points, trapezoid rule"),
        ("", "17 curves: 12 states and *f*^{(4)}, *g*″, *θ*″, *φ*″, *χ*″"),
        ("wall", "|*v* − *v*_{ref}|/|*v*_{ref}|,  *v* = *f*″, *θ*, *θ*′, *φ*, *φ*′, *g*′, *χ*′ at 0"),
        ("A", "*θ*(0) = 0.25019,   *θ*′(0) = −1.25944,   *f*″(0) = −4.20330"),
        ("", "*φ*(0) = −0.12015,   *φ*′(0) = 3.77831,   *g*′(0) = −2.87130"),
        ("also", "residuals, |B_{*i*}|;  error per window;  after Adam and final"),
        ("", "solve_bvp time to the same error (tol 10^{−3} to 10^{−8})"),
        ("claim", "arm X beats arm Y only if so in all 5 seed pairs")])

    page1 = (f'<div class="cols"><div class="col">{p["values"]}{p["eqs"]}{p["bcs"]}</div>'
             f'<div class="col">{p["points"]}{p["exact"]}{p["loss"]}</div>'
             f'<div class="col">{p["opt"]}{p["accept"]}{p["test"]}</div></div>'
             '<p class="foot">Values: configs/physical-case-pending.json. Settings: configs/pinn.json, '
             '27 November 2026; the training budgets are pilot values.</p>')

    qa = [
        answer(1, "What are the 2 000 and the 1 000 points?", "blue", [
            "A point is one position *η* between the wall (*η* = 0) and the far end (*η* = 20). The equations are checked only at these positions.",
            "**Where they sit.** Cut [0, 1] into equal slices and take one random number *s* in each. Then stretch: *η* = 20(e^{5*s*} − 1)/(e^{5} − 1). It sends *s* = 0 to the wall and *s* = 1 to *η* = 20, and squeezes small *s* toward the wall: half the points land below *η* = 1.52. This is a common way to pack grid points into a thin wall layer; the 5 is our setting.",
            "**2 000 training points** make the loss, so they move the weights. **1 000 monitor points**, drawn the same way, never change the weights: they check the network between the training points and decide whether a refine stage is kept. Both stay fixed for the run, set by the seed."]),
        answer(2, "One *η* at a time, or all 2 000 at once?", "blue", [
            "All at once. The 2 000 values go in as one column. The network applies the same weights to each row on its own and returns 2 000 rows of *f*, *g*, *θ*, *φ*, *χ*, with their derivatives. The 22 values enter only through the equations in the loss.",
            "One Adam step: all 2 000 points, one loss, one gradient, one update of every weight. No mini-batches and no new points."]),
        answer(3, "How are the 12 conditions made exact? What are *N*, *C*, *t*, *ψ*?", "cyan", [
            "*N* is what the network outputs for a field. It does not meet the conditions. *u* is what is used: *N* plus one correction per condition.",
            "Each correction is a shape times a miss. The miss is *t* − *C*[*N*]: the number the condition asks for (*t*) minus what *N* gives for it (*C*[*N*]). The shape *ψ* is a fixed curve that is 1 at its own end and fades to 0 away from it.",
            "Example, B6 and B12: *χ* = *N*_{*χ*} + e^{−*η*/0.5}(1 − *N*_{*χ*}(0)) + e^{−(20−*η*)/0.5}(0 − *N*_{*χ*}(20)). At *η* = 0 the first shape is 1 and the second is 0, so *χ*(0) = 1 whatever *N* is. The same at *η* = 20.",
            "*C* can also read a slope or a mix, as in B1: *C*[*N*] = 1.5*N*′(0) − 0.1*N*″(0). Then the shape has the right slope instead. When a field has two conditions at one end, its shapes are mixed so each counts only in its own condition.",
            "Nonlinear B4, B10, B11: *θ*(0) is taken from *N* as it is. B4 then gives one number for *θ*′(0), and that is corrected as above. So all 12 hold to about 10^{−15}, from the first step."]),
        answer(4, "Why not just *θ* = *φ* = 0 at *η* = 20 (B10, B11)?", "cyan", [
            "*θ* and *φ* die out slowly, like a power of *q* = *η* + 0.2: *θ* ≈ *C q*^{−*m*} with *m* = 0.239. At *η* = 20, *θ* is still 0.068, about a quarter of its wall value. Forcing it to 0 there cuts the tail short and pulls the wall values: an earlier cut at *η* = 10 was 5 % off in *θ*(0) and 3 % in *f*″(0).",
            "Far out, Eq. 16 becomes (1 + 0.5*A*^{3})(*θ*″ + *θ*′/*q*) + 1.76*fθ*′/*q* = 0. Its decaying solution is *θ* = *C q*^{−*m*} with *m* = 1.76*f*/(1 + 0.5*A*^{3}), and the slope of that is *θ*′ = −*mθ*/*q*. B10 sets exactly this slope at *η* = 20, so the solution leaves *η* = 20 on its decaying tail. B11 does the same for *φ* with Eq. 17.",
            "With this form the wall values at *L* = 20 are within 1.6 to 3.3 × 10^{−4} of their values for *L* → ∞ (*φ*(0): 1.8 × 10^{−3}). The form (Lentini and Keller, 1980) is our choice and still to be confirmed."]),
        answer(5, "How is the loss computed? Is there a condition loss?", "purple", [
            "**No condition loss.** The conditions are exact by construction (answer 3), so the loss holds only the five equations.",
            "At each point: (1) put the fields into Eq. *k*; what is left, *R*_{*k*}, is the error, 0 for the true solution. (2) Divide by the coefficient of the highest derivative, so the five errors have similar units. (3) Multiply by a fixed weight *s*_{*k*}(*η*). (4) Square, add the five, and average over the 2 000 points. That number is *J*.",
            "Why the weight: near the wall the equations carry 1/*q*^{4} = 625, far out almost nothing. Without it the network would fit the wall and ignore the tail. *s*_{14} = *q*^{4} cancels that growth; Levenberg-Marquardt uses a milder version.",
            "Derivatives up to *f*^{(4)} are exact, carried through the network in the same pass (Taylor jets). B1, B2, B3 add one term each (panel 6)."]),
        answer(6, "Why Adam, then L-BFGS, then Levenberg-Marquardt?", "green", [
            "Each is best at a different stage, so they run from cheap and safe to costly and precise. **Adam** follows the gradient; it copes with a rough start but is slow at the last digits. **L-BFGS** also estimates the curvature from its last 50 steps, so its steps are longer and better aimed, but only near a good answer. **Levenberg-Marquardt** uses that *J* is a sum of squares: near the answer its steps are almost Newton steps. Each costs about 20 s, so it runs last, 260 times.",
            "B0 pilot, monitor loss: Adam 9.1 → 1.7, L-BFGS 1.7 → 0.084, Levenberg-Marquardt 0.023 → 6.8 × 10^{−7} (its own scale). Estimated wall error: 4.2 after Adam, 4.1 × 10^{−5} at the end.",
            "A refine stage is undone if the monitor loss rises. The scale switch comes from pilots: log alone stalled at the wall, balanced alone left the *θ* tail flat."]),
        answer(7, "Why is acceptance needed, and how does it work?", "blue", [
            "In real use there is no reference, so the method must say by itself whether a run can be trusted. A small loss can still be wrong: *θ* can keep a constant offset far out that hardly shows in the residual, or a run can end on branch B, which meets all 12 conditions but does not decay.",
            "So each run is judged without the reference: the tail decays (*m*, *m*_{p} > 0), no constant offset (≤ 0.05), conditions met (≤ 10^{−8}), estimated wall error ≤ 10^{−3}. The estimate puts the PINN's states into the classical discrete equations and takes one Newton step: zero for an exact PINN, the PINN's error when close. Good pilots scored 4 × 10^{−5} to 3 × 10^{−4}, failed ones 0.04 and above.",
            "The rule was fixed before the campaign. Rejected runs stay in every table and are never re-run."]),
        answer(8, "How is each run tested?", "gray", [
            "After all 20 runs, every run, accepted or not, is compared with reference A on the same 4 001 positions: errors of the fields and of seven wall values, residuals, conditions, error per window, accuracy after Adam and at the end, and the solve_bvp time to the same error.",
            "A claim that one arm beats another needs the same result in all 5 seed pairs; otherwise it is reported as no consistent effect."]),
    ]
    terms = [
        ("Residual", "what is left when the fields go into an equation"),
        ("TFC", "theory of functional connections: the correction method of panel 5"),
        ("Taylor jets", "a value and its 4 derivatives sent through together"),
        ("Gradient", "how the loss changes with each weight"),
        ("Curvature", "how the gradient changes; it sets the step length"),
        ("Line search", "tries step lengths until the loss falls enough"),
        ("Jacobian *K*", "how each scaled error changes with each weight"),
        ("Gauss-Newton step", "*h* from *K*^{T}*Kh* = −*K*^{T}*r*"),
        ("Damping *μ*", "large: short, safe steps; small: Gauss-Newton"),
        ("Damped Gauss-Newton", "Levenberg-Marquardt, *μ* set by the gain"),
        ("Gain *ρ*", "the real fall of *J* over the predicted fall"),
        ("Seed", "fixes the random points and starting weights"),
        ("Window", "[0, 0.5], [0.5, 2], [2, 6] or [6, 20]"),
        ("Replay", "keeps earlier windows right while a new one trains"),
        ("Branch", "a solution of all 12 conditions; A decays, B not"),
        ("Newton step", "one correction toward the discrete solution"),
    ]
    gloss = "".join(f"<div><b>{rich(t)}</b>: {rich(d)}</div>" for t, d in terms)
    page2 = (f'<div class="qacols">{"".join(qa)}</div>'
             f'<section class="glossary"><h2>GLOSSARY</h2><div class="gl">{gloss}</div></section>'
             '<p class="foot">Status, 27 November 2026: code tested; B0 reached reference A in two pilot seeds; '
             'the training budgets are pilot values; the 20-run campaign has not run.</p>')
    pages = [("Equations, values and settings", page1), ("How it works: direct answers", page2)]
    return dict(name=name, title=title, caption=caption, pages=pages)


def box(title, tone, inner):
    fill, stroke, _ = TONES[tone]
    return (f'<section class="panel" style="background:{fill};border-color:{stroke}">'
            f'<h2>{escape(title.upper())}</h2>{inner}</section>')


def terms():
    """One page: how to say every symbol and name, and what each technical word means."""
    name = "bvp-methodology-terms"
    title = "BVP PINN: words and symbols"
    caption = ("One page to read aloud: how to say each symbol and name used in the methodology sheets, and "
               "what each technical word means, in one or two short sentences.")
    symbols = [
        ("*η*", "EE-tuh (or AY-tuh)", "position, 0 (wall) to 20 (far end)"),
        ("*f*, *g*", "f, g", "the curves of Eqs. 14 and 15"),
        ("*θ*", "THEE-tuh", "the temperature curve, Eq. 16"),
        ("*φ*", "fye", "the curve of Eq. 17"),
        ("*χ*", "kye", "the curve of Eq. 18"),
        ("*f*′", "f prime", "slope of *f* (first derivative)"),
        ("*f*″, *f*‴", "f double prime, f triple prime", "second, third derivative"),
        ("*f*^{(4)}", "f four", "fourth derivative of *f*"),
        ("*q*", "q", "*η* + 0.2"),
        ("*A*", "A", "1 − 0.8*θ*"),
        ("*m*, *m*_{p}", "m, m p", "how fast *θ* and *φ* fade far out"),
        ("*N*", "N", "raw network output"),
        ("*u*", "u", "the field after the corrections"),
        ("*ψ*", "sye", "a correction shape"),
        ("*t*, *C*[*N*]", "t;  C of N", "target; what *N* gives for it"),
        ("*R*_{14}", "R fourteen", "error of Eq. 14 at a point"),
        ("*s*_{*k*}", "s k", "fixed weight on equation *k*"),
        ("*J*", "J", "the loss"),
        ("*w*", "w", "the network weights"),
        ("∇*J*", "grad J", "gradient of the loss"),
        ("*K*^{T}", "K transpose", "the table *K* turned on its side"),
        ("*μ*", "myoo", "damping, the brake in LM"),
        ("*ρ*", "roh", "gain of an LM step"),
        ("Σ", "sum", "add them all up"),
        ("∂*r*/∂*w*", "d r by d w", "how *r* changes with *w*"),
        ("10^{−3}", "ten to the minus three", "0.001"),
        ("*q*^{−*m*}", "q to the minus m", "1/*q*^{*m*}"),
        ("e^{−*η*/0.5}", "e to the minus eta over 0.5", "1 at *η* = 0, fades fast"),
        ("→  ≈  ⇒", "goes to, about, so", ""),
    ]
    names = [
        ("PINN", "pin  (physics-informed neural network)"),
        ("TFC", "T F C  (theory of functional connections)"),
        ("Adam", "AD-um"),
        ("L-BFGS", "L B F G S"),
        ("Levenberg-Marquardt", "LEV-en-berg MAR-kwart, or just L M"),
        ("Gauss-Newton", "GOWSS NYOO-tn"),
        ("Jacobian", "juh-KOH-bee-un"),
        ("Runge-Kutta", "ROONG-uh KOOT-ah"),
        ("Lentini, Keller", "len-TEE-nee, KEL-er"),
        ("tanh", "tanch, or tan H"),
        ("SciPy, PyTorch", "SIGH-pie, PIE-torch"),
        ("solve_bvp", "solve B V P"),
        ("BVP, ODE", "B V P (boundary value problem), O D E"),
    ]

    def table(rows):
        head = "".join(f'<span class="hd">{h}</span>' for h in ("write", "say", "it is")[:len(rows[0])])
        body = "".join("".join(f"<span>{rich(c)}</span>" for c in row) for row in rows)
        cols = " ".join(["auto"] * (len(rows[0]) - 1) + ["1fr"])
        return f'<div class="say" style="grid-template-columns:{cols}">{head}{body}</div>'

    words = [
        ("The problem", [
            ("Field", "one unknown curve along *η*, such as *θ*. There are five."),
            ("Boundary condition", "a rule at one end, such as *χ*(0) = 1. There are 12: six at the wall, six at *η* = 20."),
            ("Reference", "the classical solution we trust. It only checks the PINN; it never trains it."),
            ("Branch", "one of the two solutions that meet all 12 conditions. A fades out far away, B does not. We use A."),
            ("Tail", "how a field fades far from the wall. *θ* fades slowly, like a power of *η*."),
            ("Far condition", "the rule at *η* = 20. For *θ* and *φ* it gives the slope of the fading tail instead of forcing zero."),
        ]),
        ("The network and the conditions", [
            ("Point", "one position *η* where the equations are checked: 2 000 for training, 1 000 for monitoring."),
            ("Network", "a function with 5 205 adjustable numbers, the weights. In: *η*. Out: the five fields. Training changes the weights."),
            ("Start profile", "a fixed smooth guess added to the output, so training starts from a sensible curve."),
            ("Raw output *N*", "what the network gives before any fix. It misses the conditions."),
            ("Target", "the number a condition asks for: the 1 in *χ*(0) = 1."),
            ("Miss", "target minus what *N* gives. If *N*(0) = 0.7, the miss is 0.3."),
            ("Shape", "a fixed curve that is 1 at one end and fades to 0 within about 2. It decides where a fix acts."),
            ("Correction", "shape times miss. Added to *N*, it puts that end exactly on the target and leaves the middle almost unchanged."),
            ("Built field *u*", "*N* plus all corrections, added by the TFC layer: the curve we use. It meets all 12 conditions."),
            ("Exact or hard", "a condition met by construction, for any weights. Soft would mean a penalty in the loss, met only roughly."),
            ("Taylor jets", "the value and its first four derivatives go through the network together, so the derivatives are exact."),
        ]),
        ("The loss", [
            ("Residual or error", "what is left when *u* is put into an equation. Zero means the equation holds there."),
            ("Scale *s*", "a fixed factor per equation. It stops the wall, where terms are large, from drowning the far region."),
            ("Loss *J*", "one number: the average squared error over all points and all five equations. Training makes it small."),
            ("Monitor loss", "the same number on the 1 000 monitor points. If it rises while *J* falls, the fit fails between points."),
        ]),
        ("Training", [
            ("Gradient", "for each weight, how fast the loss changes. Stepping against it lowers the loss."),
            ("Learning rate", "how far one Adam step goes. It shrinks from 0.001 to 0.0001."),
            ("Adam", "steps against the gradient, each weight with its own step size. Safe from a rough start, slow at the end."),
            ("Curvature", "how fast the gradient itself changes. It tells how long a step should be."),
            ("L-BFGS", "guesses the curvature from its last 50 steps, so its steps are longer and better aimed."),
            ("Line search", "tries a few step lengths and keeps one that lowers the loss enough."),
            ("Jacobian *K*", "a big table: how each of the 10 000 errors changes when each weight changes."),
            ("Gauss-Newton step", "the step that would remove all errors at once if they changed in straight lines."),
            ("Damping *μ*", "a brake on that step. High: short, careful steps. Low: the full step."),
            ("Levenberg-Marquardt", "Gauss-Newton with the brake reset after every step. The fastest near the answer."),
            ("Gain *ρ*", "the real drop in the loss over the predicted drop. Good gain: less brake. Bad gain: more brake."),
            ("Roll back", "if a stage makes the monitor loss worse, put the weights back as they were."),
            ("Seed", "the number that fixes every random choice. Same seed: same points, same start."),
            ("Arm, window", "an arm is one way of training, B0 to B3. A window is one piece of [0, 20]."),
            ("Replay", "while a new window trains, keep checking the old windows so they do not drift."),
            ("Continuity term", "in B1, a penalty for jumps where two window networks meet."),
        ]),
        ("Checks", [
            ("Acceptance", "a pass or fail for each run, decided without the reference."),
            ("Newton step", "one correction step of the classical solver, started from the PINN answer. Its size is about the PINN's error."),
            ("Box scheme", "our classical C++ solver on a fine grid."),
            ("Relative L2 error", "size of the error curve over size of the true curve. 0.001 means 0.1 %."),
            ("Retention", "an older window stays accurate after newer ones are trained."),
            ("Paired seeds", "arms run with the same seed share points and start, so the comparison is fair."),
        ]),
    ]
    blocks = "".join(f'<h4>{escape(group)}</h4>' + "".join(f"<p><b>{rich(t)}</b>: {rich(d)}</p>" for t, d in items)
                     for group, items in words)
    page = (f'<div class="cols"><div class="col" style="flex:0.82">'
            f'{box("1 · Symbols", "peach", table(symbols))}{box("2 · Names", "blue", table(names))}</div>'
            f'<div class="col" style="flex:1.55">{box("3 · Words, in plain terms", "green", f"<div class=words>{blocks}</div>")}'
            f'</div></div>')
    return dict(name=name, title=title, caption=caption, pages=[("Words and symbols: how to say them, what they mean", page)])


def qa(number, question, tone, items, evidence):
    """One answer: the question, short points, then the evidence it rests on, in grey."""
    _, stroke, badge = TONES[tone]

    def keep(markup):  # never split a number such as 5 205 across two lines
        return re.sub(r"(\d) (\d{3})\b", "\\1\u00a0\\2", markup)

    lis = "".join(f'<li class="bare">{item}</li>' if item.startswith("<") else f"<li>{rich(keep(item))}</li>"
                  for item in items)
    return (f'<section class="qa" style="border-color:{stroke}">'
            f'<h3><span class="badge" style="background:{badge}">{number}</span><span>{rich(question)}</span></h3>'
            f'<ul>{lis}</ul><p class="ev"><b>Evidence.</b> {rich(keep(evidence))}</p></section>')


def answers():
    """Questions and answers, each with its evidence. Part 1: the overview's boxes. Part 2: panels 4 to 9 of
    the two-page equations sheet. Part 1 is kept as first written; part 2 adds to it."""
    name = "bvp-methodology-answers"
    title = "BVP PINN: questions and answers"
    caption = ("Direct answers, each with the run, test or file it rests on. Part 1, the boxes of the one-page "
               "overview: far conditions, SymPy, the 12 first-order equations, the three classical solvers, the "
               "branches, Taylor-mode derivatives, the loss, the four arms, the learning rate, the optimizer chain, "
               "the monitor, the offset test, the Newton-step estimate, the point sets, the errors, retention and "
               "cost. Part 2, panels 4 to 9 of the equations sheet: the points and their formula, the input map, "
               "batches against marching, the correction shapes and why the formula holds, the build order, the "
               "loss steps and arm terms, every symbol of Adam, L-BFGS and Levenberg-Marquardt, the decay powers, "
               "the tail fit, the Newton-step estimate and score, and the test measures.")
    first = [
        qa(3, "What are asymptotic far conditions?", "peach", [
            "The problem asks for *θ*, *φ* → 0 as *η* → ∞. No solver reaches ∞, so every solver stops at *η* = 20.",
            "There *θ* is still 0.068, a quarter of its wall value. It fades slowly, like a power: *θ* ≈ *C q*^{−*m*}, *q* = *η* + 0.2, *m* = 0.239.",
            "*Asymptotic* means the form a curve takes far out. So we do not demand *θ* = 0 at 20, but the slope of this fading curve: "
            "*θ*′ = −*mθ*/*q* (B10). B11 does the same for *φ*."],
            "with *θ* = *φ* = 0 at *L* = 10, our first try, *θ*(0) was 5 % and *f*″(0) 3 % off their *η* → ∞ values; with B10, B11 at *L* = 20, "
            "1.6 to 3.3 × 10^{−4} (*φ*(0): 1.8 × 10^{−3}). Reference A meets B10: −0.239 × 0.06831/20.2 = −8.08 × 10^{−4} = *θ*′(20). "
            "SPEC section 8; Lentini and Keller (1980)."),
        qa(4, "What is SymPy, and why check with it?", "peach", [
            "SymPy (say SIM-pie) is a free Python library that does algebra with symbols, exactly, as on paper.",
            "We typed Eqs. 14 to 18 a second time in SymPy and compared the two copies at the locked values. The reference and the PINN share one copy, "
            "so one typing error would spoil both; a second copy that agrees rules that out."],
            "tests/test_equations_sympy.py, 4 tests, passed again on 28 November 2026."),
        qa(5, "Why 12 first-order ODEs?", "cyan", [
            "Five equations, one per field. The order of each is its highest derivative: *f*^{(4)} in Eq. 14 (4th order); *g*″, *θ*″, *φ*″, *χ*″ "
            "in Eqs. 15 to 18 (2nd order). *f*′, *f*″, *f*‴ appear inside, but they are not extra equations.",
            "solve_bvp takes first-order equations only, so each lower derivative gets its own name: *f*_{1} = *f*′, *f*_{2} = *f*″, *f*_{3} = *f*‴. "
            "Then *f*′ = *f*_{1}, *f*_{1}′ = *f*_{2}, *f*_{2}′ = *f*_{3}, and *f*_{3}′ comes from Eq. 14.",
            "Count: 4 for *f* + 2 each for *g*, *θ*, *φ*, *χ* = 12 states. Twelve unknowns need twelve conditions: B1 to B12."],
            "STATE_NAMES in reference/equations.py, line 18: *f*, *f*′, *f*″, *f*‴, *g*, *g*′, *θ*, *θ*′, *φ*, *φ*′, *χ*, *χ*′."),
        qa(6, "How do the three classical solvers work?", "cyan", [
            "**solve_bvp** (SciPy): a cubic on each piece of [0, 20]. The equations must hold at the ends and middle of every piece, B1 to B12 at the ends. "
            "Newton's method solves it all at once; pieces are added where the error is large.",
            "**Runge-Kutta shooting**: guess the 12 states at the start of a piece, march to its end in small steps, and let Newton fix the guesses until "
            "the pieces meet and B1 to B12 hold. 40 pieces, because some parts grow like e^{1.8*η*} and one long march blows up.",
            "**Box scheme** (C++): small boxes; across each, the change over the width equals the equation at the middle. One large system with B1 to B12, solved by Newton.",
            "Three methods with different errors. If they agree, the answer belongs to the problem, not to a method."],
            "against solve_bvp (1 543 points, tolerance 10^{−8}): shooting within 2.8 × 10^{−10}, the box scheme about 3 × 10^{−10} at the wall. SPEC check V10."),
        qa(7, "Why reference A, and how is decay decided?", "orange", [
            "A nonlinear problem can have more than one answer. Our searches found two that meet all 12 conditions at *L* = 20: "
            "A (*θ*(0) = 0.250) and B (*θ*(0) = 0.590).",
            "The problem asks *θ*, *φ* → 0 as *η* → ∞. In B, *f* turns negative far out and *θ*, *φ* level off near 0.67 and 1.36, so they never fade. "
            "B solves only the problem cut at 20. A is the only answer to the question asked.",
            "**Decay test.** Far out *f* is almost constant, and Eq. 16 gives *θ* ≈ *C q*^{−*m*}, *m* = 1.76*f*(20)/(1 + 0.5*A*^{3}). The bottom is positive, "
            "so the sign of *f* decides. A: *f*(20) = 0.193, *m* = 0.239, fades. B: *f*(∞) = −0.0036, *m* = −0.006, does not."],
            "48 solve_bvp starts (25 gave A, 20 B, 3 failed), 330 more starts, and 105 Newton runs of a C++ search that cannot return to a known answer: "
            "only A and B (SPEC check V6). Choosing A is ours, still to be confirmed."),
        qa(11, "What is Taylor-mode automatic differentiation?", "purple", [
            "Automatic differentiation: exact derivatives of the network, by the chain rule through every operation. No small-step differences.",
            "The usual way (PyTorch autograd) differentiates, then differentiates the result again: four nested passes for *f*^{(4)}, each about 4 times dearer.",
            "Taylor mode: with one input, each layer passes on the value and its first four derivatives together (the chain rule for tanh to 4th order). One pass gives all."],
            "77 ms against 1 682 ms at 4th order, 2 000 points (measured 22 November 2026); the same values and gradients as nested autograd to 10^{−11} "
            "(test_forward_jets_equal_nested_autograd)."),
        qa(11, "What are the scaled squares?", "purple", [
            "At each point, put the fields into Eq. *k*. What is left, *R*_{*k*}, is the residual: 0 for the true solution.",
            "Multiply it by a fixed weight that depends on *η* only (*q*^{4} for Eq. 14, *q*^{2} for the rest) and square it, so a miss of either sign counts. "
            "The loss is the mean over the points of the five added up.",
            "Why the weight: near the wall the equations carry factors up to 1/*q*^{4} = 625, far out almost nothing. Unscaled, the loss is all wall and the tail goes free."],
            "run E8 cut the unscaled loss to 2.3 × 10^{−4}, yet *θ*(0) was 0.091 against 0.250. With the scale, both pilot seeds reached A "
            "(IMPLEMENTATION_NOTES 7.1, 7.3)."),
        qa(12, "What are arms, windows, continuity and replay?", "green", [
            "**Arm**: one way of training (a word from trials). The four share the problem, points, seeds, budget and the final L-BFGS and Levenberg-Marquardt. "
            "Only the structure differs, so any difference in results comes from it.",
            "**Window**: a piece of [0, 20]: [0, 0.5], [0.5, 2], [2, 6], [6, 20]. Short near the wall, where the fields change fastest.",
            "**B0**: one network on [0, 20], the baseline.",
            "**B1**: one network per window, trained together. **Continuity**: at each join (0.5, 2, 6) neighbours must give the same 12 states; "
            "the loss adds the mean square of the jumps.",
            "**B2, B3**: one network, trained outward in four stages: up to 0.5, 2, 6, 20. The risk is forgetting: a new window spoils the old ones. "
            "**Replay** keeps the old windows in the loss.",
            "**Physics replay (B2)**: the equations stay in the loss on the old windows. **Self replay (B3)**: on the old windows the network must keep "
            "its own outputs from the end of the last stage; the equations act on the new window only."],
            "step file 37; interface_jumps and self_replay_mse in pinn/losses.py."),
        qa(12, "Why these four, and why four windows?", "green", [
            "Each answers one question: does one network reach A (B0)? Do window networks help at the wall (B1)? Does training outward while keeping "
            "what was learned help (B2, B3), and which replay is better?",
            "Four windows is a plan setting, not a tested best. The edges give each window about a quarter of the training points (31, 24, 21, 24 %); "
            "the first holds the thin wall layer. Pilot P3 is to fix them."],
            "PINN_PLAN sections 2 and 7. B1 to B3 have had only dry runs, so there are no results for them yet."),
    ]
    second = [
        qa(13, "Why a learning rate of 10^{−3} falling to 10^{−4}?", "green", [
            "The learning rate sets the step size. In Adam every weight moves by about this much per step, whatever its gradient. "
            "At 0.1 each of the 5 205 weights jumps by up to 0.1 a step, the size of the weights themselves.",
            "10^{−3} is Adam's usual start (Kingma and Ba, 2015) and what the closest papers use. Falling to 10^{−4}: big steps early, fine steps at the end.",
            "**Our test**, 28 November 2026: B0, seed 0, 1 000 points, 2 000 Adam steps, each rate falling tenfold. Loss 9.13 at the start. "
            "0.1: 5 × 10^{6} after 400 steps and still 6.9 × 10^{5} at the end, so the good start was lost. 10^{−2}: 5.89. 10^{−3}: 5.85. "
            "So 0.1 breaks the start, and 10^{−2} is no better than 10^{−3}."],
            "rerun with pinn.run --arm B0 --no-estimate --set adam_steps=2000 lr=0.1 lr_end=0.01 n_points=1000 n_monitor=500 "
            "refine=lbfgs lbfgs_iters=1. Only 2 000 steps and one seed: "
            "the pilots used 10^{−3} without a sweep, and papers R15, R45 use it too."),
        qa(13, "Why Adam, then L-BFGS, then Levenberg-Marquardt?", "green", [
            "Each works best at a different distance from the answer, so they run from cheap and rough to costly and precise.",
            "**Adam**: plain downhill steps. Safe from a poor start and cheap (about 0.1 s a step), but slow at the last digits.",
            "**L-BFGS**: also learns the curvature from its last 50 steps, so its steps are longer and better aimed, once the run is in the right valley.",
            "**Levenberg-Marquardt**: uses that the loss is a sum of squares; near the answer its step is almost a Newton step. About 20 s a step, so 260 steps, last."],
            "B0 pilot, seed 0, monitor loss: Adam 2 663 → 1.69 (861 s), L-BFGS 1.69 → 0.083 (769 s), Levenberg-Marquardt 0.026 → 6.8 × 10^{−7} on its own scale (3 943 s). "
            "L-BFGS alone stalled at 0.0106 with *f*″(0) 13 % off (E7); Levenberg-Marquardt went about 100 times lower on the same scale (X1 against X3). "
            "It was not tried from a cold start: too costly."),
        qa(14, "How does the monitor work?", "green", [
            "1 000 extra points, spread by the same rule as the training points but at other positions. They never enter a gradient, so the weights never fit them.",
            "Every 100 steps the loss is also computed there. If the training loss falls while the monitor loss rises, the network fits the 2 000 points, "
            "not the equations between them.",
            "Before and after each refine stage (14, 15) the monitor loss is compared. Higher, or not a number: the stage is undone and its starting weights put back."],
            "run E5: training loss 0.0336, monitor 0.0333, so no overfitting. In both pilot seeds both refine stages were kept. "
            "pinn/train.py, lines 148 and 223."),
        qa(16, "What is the constant offset?", "blue", [
            "The true *θ* fades far out: *θ* ≈ *C*_{2}*q*^{−*m*}. A wrong network can end with *θ* ≈ *C*_{1} + *C*_{2}*q*^{−*m*}: a constant *C*_{1} on top that never fades. That is the offset.",
            "It hides because a constant has no slope and no curvature, so far out Eqs. 16 and 17 barely change when it is added. A small loss can carry it.",
            "Test: fit *C*_{1} + *C*_{2}*q*^{−*m*} to *θ* on [10, 20]. The share |*C*_{1}|/max *θ* must be at most 0.05."],
            "reference A 0.0028, pilot seed 0 0.0011; the failed runs E8 1.8 and X4 0.61 (X4: *θ*(20) = 0.29 against 0.068). tail_fit, pinn/selfcheck.py, line 51."),
        qa(17, "What is the Newton step, and why C++?", "blue", [
            "**Newton's method** solves *F*(*z*) = 0 by one repeated move: at a guess *z*, replace *F* by its straight-line version and solve that for a correction *δz*. "
            "Near the answer, *δz* is almost exactly the guess's error.",
            "So the PINN's 12 states on 3 201 points go to the C++ box scheme as the guess, and it takes one Newton step. The step at the wall, over the value, "
            "is the estimated error. Nothing reads the reference.",
            "**Why C++**: it was already our independent check, with its own copy of the equations and its own method, so a fault on the Python side would show. "
            "It is fast: all five mesh levels solve in 0.48 s.",
            "**For training** it does nothing. It judges the finished run, so a good run can be told from a bad one without the answer, as in real use."],
            "estimated against true wall error: *φ*(0) −4.7 × 10^{−5} against −5.2 × 10^{−5} (seed 0), 7.52 × 10^{−4} against 7.43 × 10^{−4} (seed 1), "
            "*f*″(0) 0.92 against 0.84 (E3). Below 4 × 10^{−6} to 7.5 × 10^{−5}, the box scheme's own error, it cannot rank runs."),
        qa(18, "Which 4 001 points? We trained on 2 000.", "gray", [
            "The trained network is a formula: it gives *f* to *χ* at any *η*, not only at the training points.",
            "Reference A is saved on its own fixed grid of 4 001 points, packed toward the wall. The PINN is read at exactly those points, "
            "so the two are compared point by point, with no interpolation.",
            POINT_SETS],
            "eval_points in configs/reference.json; step file 51."),
        qa(18, "What are field errors and wall-value errors?", "gray", [
            "**Residual**: do the equations hold? It does not say whether the answer is right: E8 had a small residual and a wrong answer.",
            "**Field error**: whole curves against A. For each of 17 curves, the size of the gap curve over the size of A's curve on [0, 20] "
            "(relative L2), and the largest single gap.",
            "**Wall-value error**: seven single numbers at *η* = 0, *f*″, *θ*, *θ*′, *φ*, *φ*′, *g*′, *χ*′, the numbers a study of this kind reports. "
            "Relative error = |PINN − A|/|A|."],
            "pilot seed 0: *θ* relative L2 2.6 × 10^{−4} (0.026 %); *θ*(0) 0.2501906 against 0.2501853, 2.1 × 10^{−5}; worst *φ*(0), 4.3 × 10^{−4}. "
            "runs/bvp-B0-s0-3a276995/metrics.json."),
        qa(19, "Why retention and cost?", "gray", [
            "**Retention** is the point of B2 and B3: does a window stay right after later windows are trained? The error per window after each stage answers it.",
            "**After Adam and final**: all arms end with the same L-BFGS and Levenberg-Marquardt, which can wash out what the structure did. So both are reported.",
            "**Cost**: a PINN is only worth using if its time is fair against the classical solver, so solve_bvp is timed to the same error on the same machine."],
            "seed 0: largest field gap per window 0.007 to 1.0 after Adam, at most 2.3 × 10^{−4} at the end. solve_bvp reached a wall error of 1.2 × 10^{−4} "
            "in 0.14 s; the best pilot PINN took 93 minutes for 4.3 × 10^{−4} (results/P4-dry/classical_timing.json, one repeat)."),
    ]
    chain = ('<section class="glossary" style="margin-top:4.5mm"><h2>HOW THE BOXES CONNECT</h2><p class="chain">'
             + rich("**1 to 4** fix one problem, shared by both sides. **5 to 7** solve it classically and keep the answer, reference A, locked away. "
                    "**8 to 11** turn the same equations into the PINN's loss. **12 to 15** train the 20 runs. **16, 17** judge each run without the answer. "
                    "Only then do **18, 19** open reference A and grade every run, accepted or not. A claim passes only if all 5 seeds agree, and **20** reports. "
                    "**21** runs the chain in this order on Colab. Why this order: no training or judging step can see the answer, so the grades are honest; "
                    "a test reads every import of the training code to make sure.")
             + "</p></section>")
    page1 = f'<div class="qacols">{"".join(first)}</div>'
    page2 = (f'<div class="qacols">{"".join(second)}</div>{chain}'
             '<p class="foot">Numbers in circles are the box numbers of the overview. Pilot runs: B0 only, seeds 0 and 1; '
             'the 20-run campaign has not run.</p>')
    pages = [("Part 1 · Questions on the overview, boxes 3 to 12", page1),
             ("Part 1 · Questions on the overview, boxes 13 to 19", page2)] + answers_part2()
    return dict(name=name, title=title, caption=caption, pages=pages)


def patch_picture():
    """The correction shape as a picture: network N, the patch 0.3 psi_0, and u = N + patch."""
    x = lambda e: 34 + 64 * e
    y = lambda v: 104 - 86 * v
    line = lambda fn: " ".join(f"{x(e):.1f},{y(fn(e)):.1f}" for e in [k / 50 for k in range(201)])
    net = lambda e: 0.7 * math.exp(-e / 2.5)
    patch = lambda e: 0.3 * math.exp(-e / 0.5)
    ticks = "".join(f'<line x1="{x(e)}" y1="104" x2="{x(e)}" y2="107" stroke="#4b5361"/>'
                    f'<text x="{x(e)}" y="117" font-size="9.5" text-anchor="middle" fill="#4b5361">{e}</text>'
                    for e in range(5))
    sub0 = lambda rest: f'<tspan dy="2.5" font-size="7.5">0</tspan><tspan dy="-2.5">{rest}</tspan>'
    return (f'<svg class="pic" viewBox="0 0 300 122" role="img" aria-label="The correction patch near the wall">'
            f'<line x1="34" y1="104" x2="294" y2="104" stroke="#4b5361"/><line x1="34" y1="104" x2="34" y2="10" stroke="#4b5361"/>'
            f'<text x="290" y="98" font-size="10" fill="#4b5361" font-style="italic">η</text>{ticks}'
            f'<text x="29" y="{y(1) + 3:.1f}" font-size="9" text-anchor="end" fill="#4b5361">1</text>'
            f'<text x="29" y="{y(0.7) + 3:.1f}" font-size="9" text-anchor="end" fill="#4b5361">0.7</text>'
            f'<polygon points="{x(0)},{y(0)} {line(patch)} {x(4)},{y(0)}" fill="#f6d9b8" stroke="none"/>'
            f'<polyline points="{line(patch)}" fill="none" stroke="#c46a1c" stroke-width="1.4"/>'
            f'<polyline points="{line(net)}" fill="none" stroke="#6b7280" stroke-width="1.4" stroke-dasharray="4 3"/>'
            f'<polyline points="{line(lambda e: net(e) + patch(e))}" fill="none" stroke="#2f4a9a" stroke-width="1.8"/>'
            f'<circle cx="{x(0)}" cy="{y(1)}" r="2.6" fill="#2f4a9a"/><circle cx="{x(0)}" cy="{y(0.7)}" r="2.3" fill="#6b7280"/>'
            f'<text x="{x(0.55)}" y="{y(0.93):.1f}" font-size="10" fill="#2f4a9a">u = N + 0.3ψ{sub0(': χ(0) = 1 exactly')}</text>'
            f'<text x="{x(1.9)}" y="{y(0.47):.1f}" font-size="10" fill="#4b5361">N, the network: N(0) = 0.7</text>'
            f'<text x="{x(0.62)}" y="{y(0.16):.1f}" font-size="10" fill="#c46a1c">0.3ψ{sub0(': the patch, gone by η ≈ 2')}</text>'
            '</svg>')


def answers_part2():
    """Part 2: the questions on panels 4 to 9 of the equations sheet (bvp-methodology-explained.pdf)."""
    stretch = ('<table class="pts"><tr><th>Stretch</th><th>Points below 0.5</th><th>Points beyond 6</th>'
               '<th>Far gap / wall gap</th></tr>'
               + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in (
                   ("2", "7 %", "47 %", "7"), ("**5, ours**", "31 %", "24 %", "148"), ("10", "63 %", "12 %", "22 000")))
               + "</table>").replace("**5, ours**", "<b>5, ours</b>")
    p4 = [
        qa(4, "How many more points near the wall, and how?", "blue", [
            "31 % of the points, 618 of 2 000, sit in [0, 0.5], which is only 2.5 % of the length. Even spacing would put 50 there: about 12 times fewer.",
            "Neighbouring points are 0.00034 apart at the wall and 0.050 apart at *η* = 20: 148 times closer at the wall (e^{5} = 148).",
            "It is done in two steps, explained next."],
            "share below 0.5 = ln(1 + 0.5(e^{5} − 1)/20)/5 = 0.309; the histogram of the points is figure FB8; wall_points in pinn/points.py, line 8."),
        qa(4, "Why step 1 and step 2? What do we gain?", "blue", [
            "**Step 1** spreads 2 000 numbers *s* evenly over [0, 1] but still at random: one random number in each of 2 000 equal slices. "
            "Pure random numbers can leave gaps and clumps; one per slice cannot. Another seed gives other positions.",
            "**Step 2** stretches those numbers into positions *η* that are packed at the wall. Even in *s*, packed in *η*.",
            "Gain: no hole anywhere, and most points where the equations are hardest. At the wall *f*^{(4)} is −1 728 and the coefficients reach 625; far out the curves are almost flat."],
            "*f*^{(4)}(0) = −1 728 from the reference (IMPLEMENTATION_NOTES section 4); make_points in pinn/points.py, line 15."),
        qa(4, "Where does *η* = 20(e^{5*s*} − 1)/(e^{5} − 1) come from? Why 5?", "blue", [
            "It is the simplest rising curve that sends *s* = 0 to 0 and *s* = 1 to 20 and gets steeper and steeper. e^{5*s*} rises; the − 1 makes *s* = 0 give 0; "
            "dividing by e^{5} − 1 makes *s* = 1 give 20.",
            "With equal steps in *s*, each gap is the gap before it times the same factor (1.0025 here). That is a geometric grid, the usual grid of boundary-layer solvers. "
            "Our reference grid uses this same formula, with the factor set by its first gap of 0.0005.",
            "The 5 sets how hard the points are pushed to the wall:",
            stretch,
            "We took 5 so about a third of the points land in the wall layer and a quarter stay beyond *η* = 6. It is not tuned."],
            "wall_mesh in reference/solver.py, line 14 (the reference grid); pilot P2b, meant to tune the stretch, has not run; with 5 both B0 pilot seeds reached A."),
        qa(4, "Why all points at once? Why not one at a time, or marching from the wall?", "blue", [
            "**One point at a time** works for Adam, but each step then sees one place only, so the steps zigzag, and one pass over the points takes 2 000 steps instead of one. "
            "L-BFGS and Levenberg-Marquardt cannot work that way: they compare the same full loss from step to step. All 2 000 at once costs only 0.1 to 0.4 s a step here.",
            "**Marching** means solving from the wall outward, as one steps forward in time. It needs all 12 wall values at the start, but 6 of them (*θ*(0), *f*″(0) and others) "
            "are unknown: the far end sets them. Any error in them grows as you march. That is what a boundary value problem is.",
            "There is no time and no flow to follow here: *δ*^{∗} = 0 makes the equations steady, and *η* is a position.",
            "B2 and B3 are the nearest thing to marching: windows from the wall outward, but with all 12 conditions held at every stage."],
            "an error at the wall grows about 6 × 10^{5} times by *η* = 6 when marched outward (tools/marching_growth.py); single shooting failed the same way, "
            "with parts growing like e^{1.8*η*} (SPEC check V10). Step times: IMPLEMENTATION_NOTES section 5.2."),
        qa(4, "Why 2 000 training and 1 000 monitor points?", "blue", [
            "Both are pilot values, not tuned. The pilots used 1 000 and 500, reached A in both seeds, and showed no overfitting.",
            "The campaign setting doubles both. The records give no measured reason for 2 000 over 1 000; pilot P2b is meant to fix the count. "
            "2 000 costs about twice as much per step.",
            "The monitor set is half the training set, as in the pilots. It needs only enough points to see between the training points, and costs one forward pass."],
            "run E5: training loss 0.0336, monitor loss 0.0333; Adam step 0.42 s at 2 000 points against 0.20 s at 1 000 (IMPLEMENTATION_NOTES sections 5.2, 7.1, 7.3)."),
        qa(4, "Why this input map? Why not plain *η*?", "blue", [
            "The tanh layers work best when the input runs over [−1, 1]. The plain map, *x* = *η*/10 − 1, squeezes the whole wall layer [0, 0.5] into [−1, −0.95]: "
            "2.5 % of the input. The network then has almost no room for the place where the curves change fastest.",
            "The log map gives [0, 0.5] the range [−1, −0.32]: 34 % of the input. Same idea as the stretch: room for the wall.",
            "The parts: ln(1 + *η*/0.1) is a log that starts gently (almost straight below *η* = 0.1); ln 201 = ln(1 + 20/0.1) makes *η* = 20 land on 1; "
            "× 2 − 1 moves [0, 1] to [−1, 1]. The network still gets one number."],
            "with a plain map the first pilots ended with *θ*(0) = −0.031 and 0.0004 (true 0.250); run E1, with the log map and the exact conditions, had 0.070 and the right sign of *f*″(0). "
            "Both changes came together, so their shares are not separated (IMPLEMENTATION_NOTES 7.1). MLP in pinn/model.py, line 40."),
        qa(5, "What is the shape *ψ*? A picture.", "cyan", [
            patch_picture(),
            "*ψ*_{0} = e^{−*η*/0.5} is a bump at the wall: 1 at *η* = 0, 0.37 at 0.5, 0.14 at 1, 0.02 at 2, then almost 0. *ψ*_{20} is the same bump turned round, at *η* = 20.",
            "Example: the network gives *N*_{*χ*}(0) = 0.7, but B6 wants *χ*(0) = 1. The miss is 0.3. Add 0.3 × *ψ*_{0}: at the wall that adds exactly 0.3, so *χ*(0) = 1. "
            "By *η* = 2 it adds only 0.005, so the rest of the curve stays as the network made it.",
            "So a shape is a patch: full strength at its own end, gone a little way in. The miss sets its size. Training moves *N*; the patch follows and keeps the end right."],
            "the curves in the picture are computed, with *N* = 0.7e^{−*η*/2.5} as a stand-in for a network."),
    ]
    p56 = [
        qa(5, "Is *u* = *N* + Σ *ψ*(*t* − *C*[*N*]) right? How do we back it up?", "cyan", [
            "Check it on paper. Apply condition *i* to *u*. *C* is a fixed mix of values and slopes, so it goes through the sum: "
            "*C*_{*i*}[*u*] = *C*_{*i*}[*N*] + Σ_{*j*} *C*_{*i*}[*ψ*_{*j*}](*t*_{*j*} − *C*_{*j*}[*N*]).",
            "The shapes are mixed so that *C*_{*i*}[*ψ*_{*j*}] is 1 for its own condition (*j* = *i*) and 0 for every other. Then "
            "*C*_{*i*}[*u*] = *C*_{*i*}[*N*] + *t*_{*i*} − *C*_{*i*}[*N*] = *t*_{*i*}. True for any *N*, so for any weights.",
            "This needs each *C* to be such a fixed mix (linear). B4, B10 and B11 are not; the build order turns each into a plain number first."],
            "the method is the theory of functional connections (Mortari 2017, Mathematics 5(4):57; Johnston 2021). "
            "Test test_built_in_conditions_hold_for_random_weights; trained pilot seed 0: largest |B_{*i*}| = 1.1 × 10^{−16}."),
        qa(5, "Why e^{−*η*/0.5} and e^{−(20 − *η*)/0.5}?", "cyan", [
            "e^{−*η*/0.5} is 1 at the wall and fades over a length of about 0.5, the thickness of the wall layer. In e^{−(20 − *η*)/0.5}, 20 − *η* is the distance from the far end, "
            "so it is the same bump sitting at *η* = 20.",
            "Why this kind of curve: it is smooth, with every derivative (the equations need up to the 4th); its derivatives are easy; and it dies fast. "
            "The wall bump is 4 × 10^{−18} at *η* = 20, so a fix at one end does not touch the other end.",
            "For slope conditions (B1, B7, B8) the layer also uses *d* e^{−*d*/0.5}, *d*^{2} e^{−*d*/0.5}, … (*d*: distance from that end). "
            "It mixes them so each mix meets its own condition and none of the others.",
            "0.5 is our choice, not tuned. Shorter makes larger 4th derivatives; longer reaches into the middle (with 2, the far bump is still 0.1 at *η* = 6)."],
            "BC_ENFORCEMENT_REVIEW section 7: with 0.5 the mixing is well behaved (condition numbers 10 and 6), a patch's 4th derivative is at most 64 per unit of miss, "
            "and far patches are below 3 × 10^{−10} at *η* = 6. tfc_decay in configs/pinn.json."),
        qa(5, "What are the order 1 to 7 and the check?", "cyan", [
            "Some conditions use the result of others, so they are filled in order, like a form where box 3 needs the answer of box 2.",
            "1: keep *θ*(0) as the network gives it. 2: B4 turns *θ*(0) into one number, the target for *θ*′(0). 3: B5 turns that into the target for *φ*′(0). "
            "4: B2 turns that into the target for *f*(0). 5: build *f* (B2, B1, B7, B8). 6: build *g* (B3 needs *f*″(0), known after 5; B9) and *χ* (B6, B12). "
            "7: keep *f*(20), *θ*(20), *φ*(20), so *m* and *m*_{p} are numbers; B10, B11 give the targets for *θ*′(20), *φ*′(20).",
            "That is how the nonlinear B4, B10, B11 become plain targets a patch can hit.",
            "**The check:** feed in reference A's *θ*(0) = 0.25019. The chain gives *θ*′(0) = −1.25944, *φ*′(0) = 3.77831, *f*(0) = 0.08587: A's own values. So the chain copies the conditions right.",
            "Gain: the conditions never need training. Training only has to solve the five equations."],
            "the pilots of 21 November with the conditions in the loss instead stuck at *θ*(0) ≈ 0, with B4 missed by 2.3 and loss weights grown to 10^{9} to 10^{10} "
            "(steps/conditions.md). Build order: misses in pinn/constraints.py."),
        qa(6, "What is the coefficient of the highest derivative? Why divide by it?", "purple", [
            "Each equation has one highest derivative: *f*^{(4)} in Eq. 14, *g*″, *θ*″, *φ*″, *χ*″ in Eqs. 15 to 18. Its coefficient is the number in front of it.",
            "Read them from panel 2: 1.5 in front of *f*^{(4)}, 1.25 in front of *g*″, (1 + 0.5*A*^{3})/8.8 in front of *θ*″, 1/8.8 in front of *φ*″, 1 in front of *χ*″. "
            "From the 22 values they are 1 + *Δ*, 1 + *Δ*/2, (1 + Nr *A*^{3})/Pr, 1/(Le Pr) and 1/Lb.",
            "Dividing puts all five errors in the same unit: how wrong the highest derivative is. Without it Eq. 17 carries 1/8.8, and its square counts 77 times less: "
            "the network would nearly ignore Eq. 17.",
            "Dividing by a number that is never 0 does not move where an equation is 0, so the answer stays the same. The classical solver divides by the same numbers."],
            "residuals in pinn/physics.py, line 15; the same numbers are the diagonal of the matrix *M* in step file 6; (1 + 0.5*A*^{3})/8.8 stays above 0.143 on branch A."),
        qa(6, "Steps 3 and 4 in plain words", "purple", [
            "**Step 3:** multiply each error by a fixed weight that depends only on where the point is. Near the wall the equations hold parts like *f*′/*q*^{3} that are huge (*q* = 0.2 there); "
            "far out they are tiny. The weight *q*^{4} is 0.0016 at the wall and 1.7 × 10^{5} at *η* = 20, so both ends come out about the same size.",
            "**Step 4:** square each weighted error (so + and − count the same, and big misses count more), add the five, and average over the 2 000 points. That one number is *J*. Training lowers *J*.",
            "Example: at one point the five weighted errors are 0.1, 0, 0.2, 0, 0. That point adds 0.01 + 0.04 = 0.05 to the sum.",
            "Two weight sets: **log** (*q*^{4}, *q*^{2}, …) for Adam and L-BFGS; **balanced** for Levenberg-Marquardt, the same at the wall but it stops growing far out."],
            "why weight at all: part 1, box 11 (run E8). Why two sets: log alone stalled at the wall (E7), balanced alone left the *θ* tail flat (X4). residual_scale, pinn/losses.py, line 13."),
        qa(6, "What does each arm add to the loss?", "purple", [
            "**B0:** *J* only.",
            "**B1:** *J* + *λ* × (jumps)^{2}. A jump is the left network's value minus the right one's at a join (*η* = 0.5, 2, 6), for each of the 12 states. "
            "*λ* is set so this term pulls as hard as the equations, updated every 1 000 steps, at most 1 000 (Wang et al. 2023).",
            "**B2, physics replay:** *J* on the new window + 1.0 × *J* on the windows already done. The old windows keep their equations in the loss.",
            "**B3, self replay:** *J* on the new window + 1.0 × mean (*u* − old *u*)^{2} on the old windows. Old *u* is the network's own output saved at the end of the last stage.",
            "1.0 is the replay weight, a pilot value, to be chosen from 0.1, 1 and 10."],
            "step files 36, 37 and 39; loss_parts in pinn/train.py, line 57; interface_jumps and self_replay_mse in pinn/losses.py."),
        qa(6, "Why the monitor, and how does it work?", "purple", [
            "*J*_{mon} is the same *J* on the 1 000 monitor points. It never moves a weight.",
            "**Watch:** if *J* falls while *J*_{mon} rises, the network is learning the 2 000 points, not the equations between them.",
            "**Decide:** after L-BFGS and after Levenberg-Marquardt, *J*_{mon} is compared with its value before. If it went up, that stage is thrown away."],
            "part 1, box 14."),
    ]
    p789 = [
        qa(7, "What do 4 × 5 000, log scale, bias-corrected mean?", "green", [
            "B2 and B3 train in 4 stages, one more window each time, 5 000 Adam steps each: 20 000 in all, the same budget as B0 and B1. Each stage starts a fresh Adam.",
            "**Log scale**, **balanced scale:** the two weight sets of panel 6, step 3.",
            "**Bias-corrected:** *m* and *v* start at 0, so in the first steps they are too small. At step *k* Adam divides them by 1 − 0.9^{*k*} and 1 − 0.999^{*k*} to fix that."],
            "plan_stages in pinn/train.py, line 39; adam_steps in configs/pinn.json."),
        qa(7, "Adam: what are *g*, *m*, *v*, *w*?", "green", [
            "***w*:** the 5 205 weights, the numbers training changes.",
            "***g*:** ∇_{*w*}*J*, the slope: for each weight, how much *J* changes when that weight moves a little. 5 205 numbers.",
            "***m*:** a running average of *g* (0.9 old + 0.1 new, about the last 10 steps). It steadies the direction, like momentum.",
            "***v*:** a running average of *g*^{2} (about the last 1 000 steps): how big this weight's slope usually is.",
            "**Step:** *w* ← *w* − rate × *m*/(√*v* + 10^{−8}). Each weight moves against its average slope, divided by its usual size, so each moves about \"rate\" per step. 10^{−8} only stops a division by 0."],
            "Kingma and Ba (2015), Adam; the numbers are the defaults of PyTorch's torch.optim.Adam, used unchanged (pinn/train.py, line 119)."),
        qa(7, "L-BFGS: what are ∇^{2}*J*, *H*, *t*?", "green", [
            "∇^{2}*J* is the curvature: how fast the slope ∇*J* changes. It tells how far to go: far in a wide valley, short in a narrow one.",
            "The full curvature is 5 205 × 5 205 numbers, too many. L-BFGS builds a cheap stand-in for its inverse, *H*, from the last 50 steps: how far *w* moved and how much ∇*J* changed each time.",
            "***t*:** the step length, found by trying (the line search): the loss must fall enough and the slope must flatten enough (the strong Wolfe rule). Step: *w* ← *w* − *t H*∇*J*."],
            "Liu and Nocedal (1989); PyTorch's torch.optim.LBFGS with history 50 and the strong Wolfe line search (pinn/train.py, line 205)."),
        qa(7, "Levenberg-Marquardt: what are *r*, *K*, *μ*, *ρ*?", "green", [
            "***r*:** all 10 000 weighted errors (2 000 points × 5 equations). *J* is the sum of their squares, *r*^{T}*r*.",
            "***K*:** how each error changes with each weight, a table of 10 000 × 5 205 (the Jacobian).",
            "**Step *h*:** from (*K*^{T}*K* + *μI*)*h* = −*K*^{T}*r*. With *μ* = 0 this is the Gauss-Newton step: the best step if each error were a straight line in the weights.",
            "***μ*:** the brake. Big: short, safe steps downhill. Small: the full Gauss-Newton step, fast near the answer.",
            "***ρ*:** the real fall of *J* over the fall the straight-line model promised. Near 1: the model is good, lower *μ*. 0 or less: *J* rose, the step is refused and *μ* raised."],
            "Levenberg (1944), Marquardt (1963); the *μ* rule is Nielsen's (Madsen, Nielsen and Tingleff 2004); minimize in pinn/lm.py, line 83. Why the three in this order: part 1, box 13."),
        qa(8, "Acceptance without the reference: what, why?", "blue", [
            "After training each run gets a pass or a fail from the run itself and the equations only; reference A stays closed. Why: in real use there is no reference, and picking runs by the answer would fool us.",
            "Four checks, all must pass: the tails decay, no constant offset, the conditions hold, the estimated error is small."],
            "PINN_PLAN section 3, rule fixed on 24 November 2026 before the campaign; test_training_code_never_reads_the_reference checks every import."),
        qa(8, "Where do *m* and *m*_{p} come from?", "blue", [
            "Far out *f* is almost a constant, *f*(20), and products of small slopes die. Eq. 16 becomes (1 + 0.5*A*^{3})(*θ*″ + *θ*′/*q*) + 1.76*fθ*′/*q* = 0.",
            "Try *θ* = *C q*^{−*m*}: *θ*″ + *θ*′/*q* = *m*^{2}*C q*^{−*m*−2} and *θ*′/*q* = −*m C q*^{−*m*−2}. "
            "Put in: (1 + 0.5*A*^{3})*m*^{2} − 1.76*f m* = 0, so *m* = 1.76*f*/(1 + 0.5*A*^{3}).",
            "Eq. 17 the same way: *φ*″ + (1 + 1.76*f*)*φ*′/*q* = −3(*θ*″ + *θ*′/*q*). Its own fading part is *φ* = *E q*^{−*m*_{p}}, *m*_{p} = 1.76*f*. "
            "The right side, pushed by *θ*, is where the 3*mθ* in B11 comes from. 1.76 = Pr *κ* = 8.8 × 0.2.",
            "*m*, *m*_{p} > 0: *θ*, *φ* fade. 0 or less: they cannot. So the check is just whether *f*(20) > 0."],
            "two lines to redo on paper; Lentini and Keller (1980); far_conditions in reference/equations.py, line 176."),
        qa(8, "What are the tail fit, and max |B_{*i*}| ≤ 10^{−8}?", "blue", [
            "**Tail fit:** fit *θ* ≈ *C*_{1} + *C*_{2}*q*^{−*m*} on [10, 20] by least squares. *C*_{2}*q*^{−*m*} is the fading tail; *C*_{1} is a constant that never fades. "
            "|*C*_{1}| over the largest *θ* there must be at most 0.05. Our own check, added after run E8 fooled the loss (part 1, box 16).",
            "**|B_{*i*}|:** how much condition *i* is missed by the final curves, for example *χ*(0) − 1. The exact layer gives about 10^{−15}, the rounding size of 64-bit numbers. "
            "10^{−8} is a loose bar: it fails only if the layer is broken or a soft mode was used."],
            "tail_fit in pinn/selfcheck.py, line 51, and test_tail_fit_finds_a_constant_tail; reference A 0.0028, E8 1.8. boundary_max in configs/pinn.json; seed 0: 1.1 × 10^{−16}."),
        qa(8, "The Newton-step estimate in simple words", "blue", [
            "***z*:** the PINN's 12 values (*f*, *f*′, …, *χ*′) at each of 3 201 positions, the **nodes**, packed at the wall: 38 412 numbers. "
            "**C++ box scheme:** our classical solver, written in C++, with its own copy of the equations.",
            "***F*(*z*):** for each little box between two nodes, how badly the PINN's numbers miss the equations there, plus B1 to B12. All 0 for a perfect answer.",
            "Solve (∂*F*/∂*z*)*δz* = *F*(*z*): the change *δz* that would remove every miss at once if all were straight lines. Near the answer it is the PINN's error: *δz* ≈ *z* − *z*_{exact}.",
            "Same idea on paper: is *x* = 1.4 a root of *x*^{2} = 2? Miss *F* = 1.96 − 2 = −0.04; slope 2*x* = 2.8; *δx* = −0.04/2.8 = −0.0143. So *x* is about 0.0143 too small. True: √2 − 1.4 = 0.0142."],
            "Newton's method on Keller's box scheme (engine/README.md); test_engine_solves_the_same_problem recovers a known change of *θ* to 5 %; in the pilots the estimate was within 10 to 20 % of the true wall error."),
        qa(8, "How is the score made? Why? Does it help training?", "blue", [
            "Score = the largest of |*δz*(0)|/|*z*(0)| over *f*″(0), *θ*(0), *θ*′(0), *φ*′(0): the estimated relative error of the wall values, the main numbers of the study.",
            "It must be at most 10^{−3}, that is 0.1 %. Good pilots scored 4 × 10^{−5} and 3 × 10^{−4}, failed ones 0.04 and above; 10^{−3} sits between, ten times above the estimate's own floor (7.5 × 10^{−5}).",
            "It does not change training: it is the pass or fail mark after it. *φ*(0) is not in it yet; adding it is an open choice (it would fail seed 1)."],
            "SCORE_KEYS in pinn/estimate.py, line 42; selection note in configs/pinn.json; on runs E3 to E8 the score ranked the runs in the order of their true error."),
        qa(9, "Reference A and the test formulas: what, from where?", "gray", [
            "Reference A is the classical answer to the same problem: all 12 curves on 4 001 points and the wall values (*θ*(0) = 0.25019, *f*″(0) = −4.20330, …). "
            "Three solvers agree on it to about 3 × 10^{−10}. It is the answer key.",
            "The formulas are standard error measures, not derived. ***e*_{L2}**: square root of (area under (*u* − *u*_{ref})^{2}) over (area under *u*_{ref}^{2}); "
            "0.001 means the error curve is 0.1 % the size of the true curve. Areas by the trapezoid rule, because the points are uneven. ***e*_{max}**: the largest single gap. "
            "**Wall:** |*v* − *v*_{ref}|/|*v*_{ref}| for seven numbers at *η* = 0. **17 curves:** the 12 states and the 5 highest derivatives.",
            "The closest PINN papers report the same measures, so our numbers read next to theirs. The panel's other lines: part 1, boxes 18 and 19."],
            "PINN_PLAN section 4; rel_l2 in evaluation/evaluate.py, line 81; reference/locked-branchA-L20-tol1e-08/meta.json; papers R15, R45."),
    ]
    foot = ('<p class="foot">Part 2 numbers in circles are the panel numbers of the two-page equations sheet '
            '(bvp-methodology-explained.pdf). Pilot runs: B0 only, seeds 0 and 1.</p>')
    return [("Part 2 · Questions on the equations sheet, panels 4 and 5", f'<div class="qacols">{"".join(p4)}</div>{foot}'),
            ("Part 2 · Questions on the equations sheet, panels 5 and 6", f'<div class="qacols">{"".join(p56)}</div>{foot}'),
            ("Part 2 · Questions on the equations sheet, panels 7 to 9", f'<div class="qacols">{"".join(p789)}</div>{foot}')]


POINT_SETS = (
    '<table class="pts"><tr><th>Set</th><th>Count</th><th>Placed</th><th>Used for</th></tr>'
    + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{rich(c)}</td><td>{rich(d)}</td></tr>" for a, b, c, d in (
        ("Training", "2 000", "random, one per slice, packed at the wall", "the loss: moves the weights"),
        ("Monitor", "1 000", "same rule, other positions", "keep or undo a refine stage"),
        ("Estimate", "3 201", "fixed, first step 0.002", "Newton-step estimate"),
        ("Test", "4 001", "reference grid, first step 0.0005", "errors against A"),
        ("solve_bvp", "1 543", "chosen by solve_bvp", "making reference A"),
    )) + "</table>")


DOC_CSS = """
@page { size: 297mm 210mm; margin: 0 }
:root { color-scheme: light }
html, body { margin: 0; background: #ffffff; color: #1f2328; font-family: 'Diagram Serif', STIX, serif }
.page { width: 297mm; box-sizing: border-box; padding: 5.5mm 7mm 3mm; break-after: page; position: relative }
.page:last-child { break-after: auto }
header { display: flex; justify-content: space-between; align-items: baseline; margin: 0 1mm 3.6mm }
header h1 { font-size: 13pt; margin: 0; color: #2f5d46 }
header span { font-size: 8.5pt; color: #4b5361 }
.cols { display: flex; gap: 3mm; align-items: flex-start }
.col { flex: 1; display: flex; flex-direction: column; gap: 4.6mm; min-width: 0 }
.panel { position: relative; border: 1.1px solid; border-radius: 7px; padding: 3.8mm 2.2mm 1.4mm }
.panel h2, .glossary h2 { position: absolute; top: -2.5mm; left: 3mm; margin: 0; font-size: 7.4pt; letter-spacing: 0.6px;
  background: #2f5d46; color: #ffffff; border-radius: 3mm; padding: 0.45mm 2.3mm }
.eq { display: grid; grid-template-columns: 12.5mm 1fr; column-gap: 1.6mm; font-size: 8.1pt; line-height: 1.38 }
.tag { font-weight: bold; font-size: 7.4pt; color: #2f4a9a; text-align: right; white-space: nowrap }
.cells { display: grid; column-gap: 2mm }
sub, sup { font-size: 70%; line-height: 0 }
.qacols { columns: 3; column-gap: 6mm; column-fill: balance }
.qa { border-left: 2.4px solid; padding: 0 0 0 2.4mm; margin: 0 0 3mm; break-inside: auto }
.qa h3 { display: flex; align-items: center; gap: 1.6mm; font-size: 9.6pt; margin: 0 0 0.8mm; break-after: avoid }
.badge { display: inline-flex; justify-content: center; align-items: center; min-width: 4.4mm; height: 4.4mm;
  border-radius: 50%; color: #ffffff; font-size: 7.8pt; flex: none }
.qa ul { margin: 0; padding-left: 3.4mm; font-size: 8.5pt; line-height: 1.27 }
.qa li { margin: 0 0 0.55mm; break-inside: avoid }
.glossary { position: relative; border: 1.1px dashed #3d7a58; border-radius: 7px; padding: 3.4mm 2.6mm 1mm; margin-top: 2mm }
.gl { columns: 4; column-gap: 5mm; font-size: 7.9pt; line-height: 1.22 }
.gl div { margin: 0 0 0.5mm; break-inside: avoid }
.foot { margin: 1.4mm 1mm 0; font-size: 7.6pt; color: #4b5361; text-align: right }
.say { display: grid; column-gap: 3mm; font-size: 8.2pt; line-height: 1.3 }
.say .hd { font-weight: bold; font-size: 7.4pt; color: #2f4a9a; letter-spacing: 0.4px }
.words { columns: 2; column-gap: 6mm; font-size: 8.2pt; line-height: 1.27 }
.words h4 { margin: 0 0 0.8mm; font-size: 8.6pt; color: #23735a; break-after: avoid }
.words h4:not(:first-child) { margin-top: 2mm }
.words p { margin: 0 0 0.9mm; break-inside: avoid }
.qa li.bare { list-style: none; margin-left: -3.4mm }
.qa .ev { margin: 0.4mm 0 0 0; font-size: 7.7pt; line-height: 1.24; color: #4b5361 }
.pts { border-collapse: collapse; font-size: 7.7pt; line-height: 1.22; margin: 0.6mm 0 0.4mm; width: 100% }
.pts th { text-align: left; font-size: 7.2pt; color: #2f4a9a; padding: 0 1.4mm 0.3mm 0 }
.pts td { padding: 0.2mm 1.4mm 0.2mm 0; border-top: 0.6px solid #d0d4da; vertical-align: top }
.chain { margin: 0; font-size: 8.3pt; line-height: 1.3 }
.pic { display: block; width: 100%; height: auto; margin: 0.4mm 0 0.6mm }
@media screen { .page { margin: 0 auto 16px; min-height: 210mm; box-shadow: 0 0 0 1px #d0d4da } }
"""


def doc_html(doc):
    pages = "".join(
        f'<div class="page"><header><h1>{escape(head)}</h1><span>{escape(doc["title"])} · page {k} of '
        f'{len(doc["pages"])}</span></header>{body}</div>' for k, (head, body) in enumerate(doc["pages"], 1))
    text = unescape(re.sub(r"<[^>]+>", " ", pages))
    errors = []
    for word in BANNED:
        if re.search(rf"\b{word}", text.lower()):
            errors.append(f"banned word: {word}")
    if "—" in text or "–" in text:
        errors.append("dash character found; use a period, comma or colon")
    cmap = METRICS.fonts[(False, False)][0]
    missing = sorted({c for c in text if not c.isspace() and ord(c) not in cmap})
    if missing:
        errors.append("glyphs missing from STIX: " + " ".join(f"{c!r} U+{ord(c):04X}" for c in missing))
    if errors:
        raise SystemExit(f"{doc['name']}: check failed\n  " + "\n  ".join(errors))
    css = font_css([text, doc["title"]])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(doc['title'])}</title>
<!-- Generated by tools/build_diagrams.py. Edit that file, not this one. -->
<style>
{css}
{DOC_CSS}
</style>
</head>
<body>
{pages}
</body>
</html>
"""


def export_doc(doc, html_path):
    """Print to PDF; stop if the pages do not come out as exactly the planned A4 sheets."""
    import pymupdf

    pdf_path = html_path.with_suffix(".pdf")
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={profile}", "--virtual-time-budget=5000",
                        f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                       check=True, capture_output=True)
    document = pymupdf.open(pdf_path)
    if document.page_count != len(doc["pages"]):
        raise SystemExit(f"{pdf_path.name}: expected {len(doc['pages'])} pages, got {document.page_count}: "
                         "a page is too full")
    document.set_metadata({"title": doc["title"], "subject": doc["caption"],
                           "creator": "tools/build_diagrams.py", "producer": "Chrome and PyMuPDF"})
    document.saveIncr()
    for k, page in enumerate(document, 1):
        zoom = 2400 / page.rect.width
        page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).save(
            html_path.with_name(f"{html_path.stem}-page{k}.png"))


# ---------------------------------------------------------------- export

def font_css(strings):
    text = "".join(set("".join(strings))) + "0123456789 "
    rules = []
    for (bold, italic), path in FONT_FILES.items():
        options = subset.Options()
        options.flavor = "woff"
        options.layout_features = ["*"]
        font = subset.load_font(str(path), options)
        subsetter = subset.Subsetter(options)
        subsetter.populate(text=text)
        subsetter.subset(font)
        buffer = io.BytesIO()
        subset.save_font(font, buffer, options)
        data = base64.b64encode(buffer.getvalue()).decode()
        rules.append(f"@font-face{{font-family:'Diagram Serif';src:url(data:font/woff;base64,{data}) format('woff');"
                     f"font-weight:{700 if bold else 400};font-style:{'italic' if italic else 'normal'}}}")
    return "\n".join(rules)


def html(scene):
    svg = scene.svg()
    css = font_css(scene.strings + [scene.title, scene.caption])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(scene.title)}</title>
<!-- Generated by tools/build_diagrams.py. Edit that file, not this one. -->
<style>
{css}
@page {{ size: 297mm 210mm; margin: 0 }}
:root {{ color-scheme: light }}
html, body {{ margin: 0; background: #ffffff; color: {INK}; font-family: 'Diagram Serif', STIX, serif }}
figure {{ margin: 0 auto; padding: 16px; max-width: 1400px; box-sizing: border-box }}
figure svg {{ display: block; width: 100%; height: auto }}
figcaption {{ font-size: 15px; line-height: 1.45; margin: 10px 4px 0; color: #3b4049 }}
@media print {{
  figure {{ padding: 0; max-width: none }}
  figure svg {{ width: 297mm; height: 210mm }}
  figcaption {{ display: none }}
}}
</style>
</head>
<body>
<figure>
{svg}
<figcaption>{escape(scene.caption)} Source: tools/build_diagrams.py; style follows methodology-flowchart-a4.pdf.</figcaption>
</figure>
</body>
</html>
"""


def export(scene, html_path):
    import pymupdf

    pdf_path = html_path.with_suffix(".pdf")
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={profile}", "--virtual-time-budget=5000",
                        f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                       check=True, capture_output=True)
    document = pymupdf.open(pdf_path)
    if document.page_count != 1:
        raise SystemExit(f"{pdf_path.name}: expected one page, got {document.page_count}")
    document.set_metadata({"title": scene.title, "subject": scene.caption,
                           "creator": "tools/build_diagrams.py", "producer": "Chrome and PyMuPDF"})
    document.saveIncr()
    page = document[0]
    html_path.with_suffix(".svg").write_text(page.get_svg_image(text_as_path=True))
    zoom = 2400 / page.rect.width
    page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).save(
        html_path.with_name(html_path.stem + "-preview.png"))


def merge(paths, target, title, caption):
    """One PDF with the given one-page PDFs in order."""
    import pymupdf

    book = pymupdf.open()
    for path in paths:
        with pymupdf.open(path) as page:
            book.insert_pdf(page)
    book.set_metadata({"title": title, "subject": caption, "creator": "tools/build_diagrams.py",
                       "producer": "Chrome and PyMuPDF"})
    book.save(target)


def main():
    global METRICS
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--no-export", action="store_true", help="write HTML only, skip PDF, SVG and PNG")
    parser.add_argument("--only", choices=("summary", "compact", "detailed", "overview", "explained", "terms", "answers"),
                        help="build one set of figures only")
    args = parser.parse_args()
    METRICS = Metrics()
    figures = ROOT / "docs/methodology/figures"
    sets = {"summary": (figures, (methodology, architecture)), "compact": (figures, (compact,)),
            "detailed": (figures / "detailed", DETAIL_PAGES), "overview": (figures, (overview,))}
    for name, (folder, builds) in sets.items():
        if args.only and args.only != name:
            continue
        folder.mkdir(parents=True, exist_ok=True)
        for build in builds:
            scene = build()
            scene.validate()
            path = folder / f"{scene.name}.html"
            path.write_text(html(scene))
            if not args.no_export:
                export(scene, path)
            print(f"built {scene.name}: {len(scene.nodes)} nodes, {len(scene.paths)} arrows")
        if name == "detailed" and not args.no_export:
            merge([folder / f"{build().name}.pdf" for build in builds], figures / "bvp-methodology-detailed.pdf",
                  "BVP PINN detailed methodology",
                  "Six pages, steps 1 to 72: the fixed problem with the reduced equations, the classical reference, "
                  "the PINN model, training one run, acceptance and evaluation, and the main run on Colab.")
            print("built bvp-methodology-detailed.pdf: 6 pages")
    for kind, make in (("explained", explained), ("terms", terms), ("answers", answers)):
        if args.only and args.only != kind:
            continue
        doc = make()
        path = figures / f"{doc['name']}.html"
        path.write_text(doc_html(doc))
        if not args.no_export:
            export_doc(doc, path)
        print(f"built {doc['name']}: {len(doc['pages'])} page(s)")


if __name__ == "__main__":
    main()
