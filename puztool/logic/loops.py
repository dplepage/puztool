import funcy as fy
from .grids import _mk_grid
from .base import Solvable
from .domain import IntDomain, BoolDomain
from puztool.geom import EdgeIterator, as_shape
import typing as t
import numpy as np
from z3 import z3


class EdgeSet(EdgeIterator, Solvable):
    _next_id = 0

    @classmethod
    def get_id(cls):
        cls._next_id += 1
        return cls._next_id - 1

    def __init__(self, shape, domain=None, loop=True, single_loop=True,
                 idstr=None):
        if domain is None:
            domain = BoolDomain()
        if idstr is None:
            idstr = f"edgset{self.get_id()}"
        rows, cols = as_shape(shape)
        v = _mk_grid((rows, cols + 1), domain, idstr + "_v")
        h = _mk_grid((rows + 1, cols), domain, idstr + "_h")
        super().__init__(v, h)
        self.domain = domain
        self.shape = (rows, cols)
        self.loop = loop
        self.regions = True
        self.single_loop = single_loop
        self.loop_index = None
        if single_loop:
            num_corners = (rows + 1) * (cols + 1)
            self.loop_index = _mk_grid((rows + 1, cols + 1),
                                       IntDomain(-num_corners, num_corners),
                                       idstr + "_li")

    def uniques(self):
        # don't include loop_index even if we have one - it's not unique.
        return list(self.v.flat) + list(self.h.flat)

    @fy.collecting
    def constraints(self):
        yield from self.domain.cons(self.v.flat)
        yield from self.domain.cons(self.h.flat)
        if self.regions:
            yield from self._region_cons()
        if self.loop:
            yield from self._loop_cons()
        if self.single_loop:
            yield from self._single_loop_cons()

    @fy.collecting
    def _region_cons(self):
        # Corners cannot have only one edge
        for point, c in self.iter_corners():
            vars = tuple([(v, 1) for v in c.values()])
            yield ~z3.PbEq(vars, 1)

    @fy.collecting
    def _loop_cons(self):
        # Every corner must have either no edges or exactly two edges
        for point, c in self.iter_corners():
            vars = tuple([(v, 1) for v in c.values()])
            yield z3.PbEq(vars, 0) | z3.PbEq(vars, 2)

    @fy.collecting
    def _single_loop_cons(self):
        # Single loop constraint: assign an index to each corner of the loop.
        # These must all be unique, and satisfy A) that any corner the loop
        # doesn't visit has a negative index, and B) the values on either side
        # of an edge are positive and differ by exactly 1 unless one of them is
        # zero. A loop can't satisfy this constraint unless it has 0 on it, and
        # there can only be one 0 because of distinctness, so there must be
        # exactly one loop.
        yield z3.Distinct(*self.loop_index.flat)
        for e in self.iter_edges():
            sv = self.loop_index[e.start]
            ev = self.loop_index[e.end]
            oneoff = z3.Or(ev == sv + 1, sv == ev + 1, sv == 0, ev == 0)
            yield z3.Implies(e.val, oneoff)
        for point, c in self.iter_corners():
            empty = z3.And(*(~var for var in c.values()))
            yield z3.Implies(empty, self.loop_index[point] < 0)

    def reify(self, soln):
        return EdgeIterator(soln(self.v), soln(self.h))
