import typing as t
import numpy as np

from .point import DIRS, Point, Shapeable

T = t.TypeVar("T")

class Edge(t.Generic[T], t.NamedTuple):
    '''An Edge is a helper containing a value and nearby coordinates.'''
    start: Point
    end: Point
    left: Point
    right: Point
    val: T

    def sym(self) -> "Edge[T]":
        return Edge(
            start=self.end,
            end=self.start,
            left=self.right,
            right=self.left,
            val=self.val)

# class FullGrid(t.Generic[T], Shapeable):
#     def __init__(self, vals:np.ndarray[T]):
#         self.vals = vals
#         self.v = v
#         self.h = h


class EdgeIterator(t.Generic[T]):
    def __init__(self, v, h):
        self.v = v
        self.h = h
        rows, cols = self.h.shape
        self.shape = (rows-1, cols)

    def __getitem__(self, coords: Point) -> dict[str, T]:
        r, c = coords
        return dict(n=self.h[r, c], s=self.h[r + 1, c],
                    w=self.v[r, c], e=self.v[r, c + 1])

    def corner(self, coords: Point):
        p = Point.as_point(coords)

        def get(m:Shapeable, p: Point):
            return m[p] if p.is_in(m) else None
        edges = dict(n=get(self.v, p - (1, 0)),
                     s=get(self.v, p),
                     w=get(self.h, p - (0, 1)),
                     e=get(self.h, p))
        return {k: v for (k, v) in edges.items() if v is not None}

    def iter_corners(self):
        rows, cols = self.h.shape
        cols += 1
        for r, c in np.ndindex(rows, cols):
            yield Point(r, c), self.corner((r, c))

    def iter_edges(self, ext=True, sym=False):
        rows, cols = self.shape
        # horizontal edges
        for r, c in np.ndindex(rows + 1, cols):
            if c not in (0, cols - 1) or ext:
                e = Edge(start=Point(r, c),
                         end=Point(r, c + 1),
                         left=Point(r - 1, c),
                         right=Point(r, c),
                         val=self.h[r, c])
                yield e
                if sym:
                    yield e.sym()
        # vertical edges
        for r, c in np.ndindex(rows, cols + 1):
            if r not in (0, rows - 1) or ext:
                e = Edge(start=Point(r, c),
                         end=Point(r + 1, c),
                         left=Point(r, c),
                         right=Point(r, c - 1),
                         val=self.v[r, c])
                yield e
                if sym:
                    yield e.sym()
