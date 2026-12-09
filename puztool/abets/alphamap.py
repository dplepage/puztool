from puztool.text import fmt
from IPython.display import HTML, display
import numpy as np


def canon(xform: str) -> str:
    """
    >>> canon("")
    ""
    >>> canon("3'")
    "'1"
    >>> canon("1v2v3v4v'5'4'3v231")
    "2"
    """
    flipped = False
    rot = 0
    extra = ""
    for c in xform:
        if c == "'":
            flipped = not flipped
            rot = -rot
        elif c == "v":
            rot += 2
            flipped = not flipped
            rot = -rot
        elif c in "0123456789":
            rot += int(c)
        else:
            extra += c
    base = "'" if flipped else ""
    rot = rot % 4
    if rot == 2 and flipped:
        base = "v"
    elif rot:
        base = f"{base}{rot}"
    return f"{base}{extra}"


class AlphaMap:
    def __init__(self, font: str | None = None, size=None, render=lambda x: x):
        self.xforms = dict()
        self.render = render
        self.font = font
        self.size = size

    def add(self, a, xform, b, both=False):
        xform = canon(xform)
        d = self.xforms.setdefault(a, {})
        assert d.get(xform, b) == b, f"{a}{xform}->{d[xform]} and {b}"
        d[xform] = b
        if both:
            self.add(b, xform, a, False)

    def add_rots(self, *quads):
        for quad in quads:
            n = len(quad)
            for i in range(n):
                for j in range(4):
                    self.add(quad[i], str(j + 1), quad[(i + j + 1) % n])

    def add_pairs(self, pair_dict: dict[str, list[str]], both: bool = True):
        for op, pairs in pair_dict.items():
            for a, b in pairs:
                self.add(a, op, b, both)

    def resolve(self, c, unknown="keep"):
        if isinstance(c, np.ndarray):
            return np.vectorize(lambda x: self.res1(x, unknown))(c)
        return self.res1(c, unknown)

    def style(self):
        d = {"font-family": self.font, "font-size": f"{self.size}pt"}
        return "; ".join(f"{k}:{v}" for k, v in d.items() if v)

    def disp(self, s, unknown="keep"):
        s = fmt(np.vectorize(self.render)(self.resolve(s, unknown)))
        s = s.replace("\n", "<br/>").replace(" ", "_")
        display(HTML(f"<span style='{self.style()}'>{s}</span>"))

    def label(self, c):
        face = f'face="{self.font}"' if self.font else ""
        size = f'point-size="{self.size}"' if self.size else ""
        return f"<font {face} {size}>{self.render(c)}</font>"

    def _res1(self, c, xform):
        cur = c
        for i, x in enumerate(xform):
            m = self.xforms.get(cur, {})
            if x in m:
                cur = m[x]
            elif x == "v":
                cur = self._res1(cur, "'2")
            elif x in ["23456789"]:
                cur = self._res1(cur, "1" * int(x))
            else:
                return cur + xform[i:]
        return cur

    def res1(self, c, unknown="keep"):
        if c[0] == " ":
            return " "
        xform = canon(c[1:])
        cur = self._res1(c[0], xform)
        if len(cur) > 1:
            if unknown == "keep":
                return cur
            elif unknown == "simplify":
                return cur[0]
            else:
                return unknown
        return cur
