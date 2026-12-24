"""Turns a page of an Open Adapted Paper Format (OAPF) file into an SVG picture.

    python oapf_to_svg.py paper.oapf [page] > page.svg

A small example reader for the format, using nothing but Python itself.
Section numbers refer to SPECIFICATION.md.
Licensed under CC BY 4.0: Open Adapted Paper Format (OAPF) by ClearLine Paper Studio.
"""
import json, math, sys
from html import escape

# Widths of ASCII characters in Helvetica and Arial, in thousandths of the type size
NARROW = {**dict.fromkeys("ijl'", 222), **dict.fromkeys(" !,./:;I[]\\ft|", 278), **dict.fromkeys("r()-`", 333), **dict.fromkeys("ckJsvxyz", 500),
          **dict.fromkeys("ABEKPSVXY&", 667), **dict.fromkeys("CDHNRUw", 722), **dict.fromkeys("GOQ", 778), "M": 833, "m": 833, "W": 944, "F": 611, "T": 611, "Z": 611, "@": 1015, "%": 889}


# How wide other fonts run beside Helvetica
WIDER = {"Atkinson Hyperlegible": 1.03, "Luciole": 1.15}
stretch = 1


def text_width(text, size):
    return sum(NARROW.get(c, 556) for c in text) * size * stretch / 1000


def wrap(text, width, size):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            longer = f"{line} {word}" if line else word
            if line and text_width(longer, size) > width:
                lines.append(line)
                line = word
            else:
                line = longer
        lines.append(line)
    return lines


class Page:
    def __init__(self, document, number):
        major = str(document.get("oapf", "")).split(".")[0]
        if major != "1":
            raise ValueError("This reader knows version 1 of the format only.")
        if document.get("requires"):
            raise ValueError("The file needs extensions this reader does not have.")
        self.pages = document["pages"]
        self.number = number
        self.page = self.pages[number - 1]
        self.sheet = document["sheets"][self.page["sheet"]]
        self.resources = document.get("resources", {})
        global stretch
        stretch = WIDER.get(next(iter(self.sheet.get("font", {}).get("family", [])), ""), 1)
        self.items = {i["id"]: i for i in self.sheet.get("items", []) if "id" in i}
        self.out = []

    # Section 9: say what could not be shown, and go on
    def fault(self, what):
        print(f"Not shown: {what}.", file=sys.stderr)

    # ---------- painting ----------
    def stroke(self, pen):
        pen = self.sheet.get("pens", {}).get(pen, {}) if isinstance(pen, str) else pen or {}
        dash = f' stroke-dasharray="{" ".join(map(str, pen["dash"]))}"' if pen.get("dash") else ""
        cap = ' stroke-linecap="round"' if pen.get("cap") == "round" else ""
        return f'stroke="{escape(pen.get("color", "#000000"))}" stroke-width="{pen.get("width", 0.5)}"{dash}{cap}'

    def line(self, x1, y1, x2, y2, pen):
        self.out.append(f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" {self.stroke(pen)}/>')

    def rect(self, x, y, w, h, pen=None, fill=None):
        self.out.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{escape(fill or "none")}" {self.stroke(pen) if pen else ""}/>')

    def polyline(self, points, pen):
        self.out.append(f'<polyline points="{" ".join(f"{x:.3f},{y:.3f}" for x, y in points)}" fill="none" stroke-linejoin="round" {self.stroke({**pen, "cap": "round"})}/>')

    def dot(self, x, y, radius, color):
        self.out.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{radius:.3f}" fill="{escape(color)}"/>')

    def words(self, text, x, baseline, size, color="#000000", weight=400, align="left", **_):
        if not text:
            return
        text = text.replace("{page}", str(self.number)).replace("{pages}", str(len(self.pages))) if weight else text
        family = ", ".join(self.sheet.get("font", {}).get("family", ["sans-serif"]))
        anchor = {"center": "middle", "right": "end"}.get(align, "start")
        self.out.append(f'<text x="{x:.3f}" y="{baseline:.3f}" font-size="{size:.3f}" font-family="{escape(family)}" font-weight="{weight or 400}" '
                        f'text-anchor="{anchor}" fill="{escape(color)}" xml:space="preserve">{escape(text)}</text>')

    # ---------- section 4: what is printed ----------
    def item(self, i):
        kind = i.get("type")
        if kind == "line":
            self.line(*i["from"], *i["to"], i.get("pen"))
        elif kind == "rect":
            self.rect(i["x"], i["y"], i["width"], i["height"], i.get("pen"), i.get("fill"))
        elif kind == "ellipse":
            self.out.append(f'<ellipse cx="{i["x"] + i["width"] / 2}" cy="{i["y"] + i["height"] / 2}" rx="{i["width"] / 2}" ry="{i["height"] / 2}" fill="{escape(i.get("fill", "none"))}" {self.stroke(i["pen"]) if i.get("pen") else ""}/>')
        elif kind == "path":
            self.out.append(f'<path d="{escape(i["d"])}" fill="{escape(i.get("fill", "none"))}" {self.stroke(i["pen"]) if i.get("pen") else ""}/>')
        elif kind == "text":
            self.words(**{k: v for k, v in i.items() if k in ("text", "x", "baseline", "size", "color", "weight", "align")})
        elif kind == "ruling":
            self.ruling(i)
        elif kind == "grid":
            self.grid(i)
        elif kind == "image":
            r = self.resources.get(i["resource"])
            if not r:
                return self.fault(f'there is no picture "{i["resource"]}"')
            self.out.append(f'<image x="{i["x"]}" y="{i["y"]}" width="{i["width"]}" height="{i["height"]}" href="data:{escape(r["type"])};base64,{escape(r["data"])}"/>')
        elif kind not in ("field", "space"):
            if not i.get("fallback"):
                self.fault(f'items of type "{kind}" are not known')
            for f in i.get("fallback", []):
                self.item(f)

    def ruling(self, i):
        box, rows = i["box"], i["rows"]
        left, right = box["x"], box["x"] + box["width"]
        step, height = rows["height"] + rows.get("gap", 0), rows["height"]
        for r in range(rows["count"]):
            top = box["y"] + r * step
            for n in i.get("lines", []):
                if r == 0 or n.get("rows") != "first":
                    self.line(left, top + n["at"] * height, right, top + n["at"] * height, n.get("pen"))
            for side, x in (("left", left), ("right", right)):
                if side in i.get("ends", {}):
                    self.line(x, top, x, top + height, i["ends"][side])
        margin, verticals = i.get("margin", {}), i.get("verticals", [])
        if margin.get("pen") and verticals:
            for r in range(rows["count"]):
                for part in range(1, margin.get("parts", 1)):
                    y = box["y"] + r * step + height * part / margin["parts"]
                    self.line(left, y, verticals[0]["x"], y, margin["pen"])
        for v in verticals:
            self.line(v["x"], box["y"], v["x"], box["y"] + rows["count"] * step - rows.get("gap", 0), v.get("pen"))

    def grid(self, i):
        box, (ox, oy), cell = i["box"], i["origin"], i["cell"]
        left, top, right, bottom = box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]
        major = i.get("major", {})
        for pen, heavy in ((i.get("pen"), False), (major.get("pen"), True)):
            for c in range(i["columns"] + 1):
                if (c in major.get("columns", [])) == heavy:
                    self.line(ox + c * cell["width"], top, ox + c * cell["width"], bottom, pen)
            for r in range(i["rows"] + 1):
                if (r in major.get("rows", [])) == heavy:
                    self.line(left, oy + r * cell["height"], right, oy + r * cell["height"], pen)
        labels = i.get("labels", [])
        for b in (n["background"] for n in labels if "background" in n):
            self.rect(b["x"], b["y"], b["width"], b["height"], fill=b["color"])
        for n in labels:
            self.item({**n, "type": "text"})
        axes = i.get("axes")
        if axes:
            x, y = ox + axes["column"] * cell["width"], oy + axes["row"] * cell["height"]
            length, half = axes.get("arrow", {}).get("length", 0), axes.get("arrow", {}).get("width", 0) / 2
            pen = self.sheet.get("pens", {}).get(axes["pen"], {}) if isinstance(axes["pen"], str) else axes["pen"]
            self.line(left + length / 2, y, right - length / 2, y, pen)
            self.line(x, top + length / 2, x, bottom - length / 2, pen)
            if length:
                for a in ((right, y, right - length, y - half, right - length, y + half), (left, y, left + length, y - half, left + length, y + half),
                          (x, top, x - half, top + length, x + half, top + length), (x, bottom, x - half, bottom - length, x + half, bottom - length)):
                    self.out.append(f'<polygon points="{" ".join(f"{v:.3f}" for v in a)}" fill="{escape(pen["color"])}"/>')
            if axes.get("dot"):
                self.dot(x, y, axes["dot"], pen["color"])

    # ---------- section 5: what a person put on the page ----------
    def typed(self, c):
        i = self.items.get(c["in"])
        if not i:
            return self.fault(f'there is no item "{c["in"]}" to type in')
        rows = i.get("rows")
        top = i["box"]["y"] + (c["row"] - 1) * (rows["height"] + rows.get("gap", 0)) if "row" in c and isinstance(rows, dict) else 0
        margin = c.get("place") == "margin"
        w = i.get("margin" if margin else "writing")
        if not w:
            return
        if "baseline" in w:
            size = min(w["size"], w["size"] * w["width"] / max(0.01, text_width(c["text"], w["size"])))
            self.words(c["text"], w["x"], top + w["baseline"], size, w.get("color", "#000000"), weight=0)
        else:
            y = top + w["y"] + (w["height"] * (c.get("part", 1) - 1) if margin else 0)
            self.area(c["text"], w["x"], y, w["width"], w["size"], w.get("lineHeight", 1.2), w.get("color", "#000000"), w["height"])

    def area(self, text, x, y, width, size, spacing, color, height=None):
        lines = wrap(text, width, size)
        if height is not None:
            lines = lines[:max(1, int(height / (size * spacing)))]
        for n, line in enumerate(lines):
            self.words(line, x, y + size * (0.95 + n * spacing), size, color, weight=0)

    def mark(self, c):
        kind, pen = c["type"], c.get("pen", {})
        if kind not in ("ink", "dot", "line", "arrow", "rect", "ellipse"):
            return self.fault(f'content of type "{kind}" is not known')
        if kind == "ink":
            n = len(c.get("channels", ["x", "y"]))
            points = [tuple(c["points"][k:k + 2]) for k in range(0, len(c["points"]) - n + 1, n)]
            if len(points) == 1:
                self.dot(*points[0], pen["width"] / 2, pen["color"])
            else:
                self.polyline(points, pen)
        elif kind == "dot":
            self.dot(*c["at"], c["radius"], c["color"])
        elif kind in ("line", "arrow", "rect", "ellipse"):
            (x1, y1), (x2, y2) = c["from"], c["to"]
            if kind == "line":
                self.polyline([(x1, y1), (x2, y2)], pen)
            elif kind == "rect":
                self.polyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)], pen)
            elif kind == "ellipse":
                turn = [k * math.pi / 36 for k in range(73)]
                self.polyline([((x1 + x2) / 2 + abs(x2 - x1) / 2 * math.cos(a), (y1 + y2) / 2 + abs(y2 - y1) / 2 * math.sin(a)) for a in turn], pen)
            else:
                a, head = math.atan2(y2 - y1, x2 - x1), c.get("head", 4)
                barbs = [(x2 - head * math.cos(a + s), y2 - head * math.sin(a + s)) for s in (0.5, -0.5)]
                self.polyline([(x1, y1), (x2, y2), barbs[0], (x2, y2), barbs[1]], pen)

    def card(self, c):
        (x, y), (px, py), spacing = c["at"], c.get("padding", [0, 0]), c.get("lineHeight", 1.25)
        width = c["width"] - px * 2
        if c["type"] == "note":
            count = len(wrap(c["text"], width, c["size"]))
            self.rect(x, y, c["width"], count * c["size"] * spacing + py * 2, c.get("pen"), c.get("background"))
        self.area(c["text"], x + px, y + py, width, c["size"], spacing, c.get("color", "#000000"))

    def svg(self):
        size, content = self.sheet["size"], self.page.get("content", [])
        w, h = size["width"], size["height"]
        self.rect(0, 0, w, h, fill=self.sheet.get("color", "#ffffff"))
        for c in content:
            if c.get("layer") == "under":
                self.mark(c)
        for c in content:
            if c["type"] == "fill":
                g = self.items.get(c["in"], {})
                if g.get("type") != "grid":
                    self.fault(f'there is no grid "{c["in"]}" to color')
                    continue
                for col, row in zip(c["cells"][::2], c["cells"][1::2]):
                    self.rect(g["origin"][0] + col * g["cell"]["width"], g["origin"][1] + row * g["cell"]["height"], g["cell"]["width"], g["cell"]["height"], fill=c["color"])
        for i in self.sheet.get("items", []):
            self.item(i)
        for c in content:
            if c["type"] == "text":
                self.typed(c)
        for c in content:
            if c["type"] not in ("text", "fill", "note", "label") and c.get("layer") != "under":
                self.mark(c)
        for c in content:
            if c["type"] in ("note", "label"):
                self.card(c)
        about = " ".join(filter(None, [self.sheet.get("description"), self.page.get("description")]))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}" role="img">'
                f'<title>{escape(about)}</title>\n' + "\n".join(self.out) + "\n</svg>\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8-sig") as file:
        paper = json.load(file)
    sys.stdout.reconfigure(encoding="utf-8")
    print(Page(paper, int(sys.argv[2]) if len(sys.argv) > 2 else 1).svg(), end="")
