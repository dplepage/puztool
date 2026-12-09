# forward references will require this __future__ until python 3.14 (PEP-563)
from __future__ import annotations
import numbers
import typing as t
import numpy as np
import operator


@t.runtime_checkable
class Indexable(t.Protocol):
    """Abstract base class for things with .shape that can be indexed by two-tuples.

    This includes numpy ndarrays but also various user-defined types.
    """

    shape: tuple[int, int]

    def __getitem__(self, p: object) -> object:
        pass


# x = np.array([1,2,3])
# def foo(s: Indexable) -> np.ndarray:
#     return s[0, 0]

# foo(x)

"""Things that can be converted to a (rows, cols) shape.

An Indexable has a .shape; a tuple[int, int] is assumed to be (rows, cols); an
integer n is treated as shape (n, n).
"""
Shapeable = t.Union[int, tuple[int, int], Indexable]


class Point[T: (float, int)](t.NamedTuple):
    """A two-tuple of (row, column) that can be used to index into things.

    This is preferable to e.g. using a numpy ndarray because indexing one
    ndarray by another has special meaning.

    Use .r and .c to access elements; .__getitem__ returns directions:
    >>> Point(3,3)['n']
    Point(2, 3)
    >>> Point(0,0)['nw', 'ne']
    Point(-2, 1)
    """

    r: T
    c: T

    def is_in(self, bound1: Shapeable, bound2: Shapeable | None = None) -> bool:
        """Test if self is within some bounding box.

        Like with normal indexing, lower bounds are inclusive and upper bounds exclusive.
        If only one bound is provided, the other is assumed to be (0,0).

        >>> Point(3,3).is_in(Shape(5,5))
        True
        >>> Point(3,3).is_in(Shape(3,3))
        False
        """
        r1, c1 = as_shape(bound1)
        if bound2 is not None:
            r2, c2 = as_shape(bound2)
        else:
            r2, c2 = 0, 0
        r1, r2 = min(r1, r2), max(r1, r2)
        c1, c2 = min(c1, c2), max(c1, c2)
        return r1 <= self.r < r2 and c1 <= self.c < c2

    def is_integral(self) -> bool:
        return float(self.r).is_integer() and float(self.c).is_integer()

    def __getitem__(self, ds):  # type: ignore
        if isinstance(ds, int):
            return tuple(self)[ds]
        if not isinstance(ds, tuple):
            ds = (ds,)
        new = Point(*self)
        for d in ds:
            new += DIRS[d]
        return new

    @staticmethod
    def as_point(other) -> Point[int | float]:
        if isinstance(other, Point):
            return other
        if isinstance(other, (np.ndarray, list, tuple)):
            return Point(*other)
        if isinstance(other, (float, int)):
            return Point(other, other)
        raise NotImplementedError()

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.r}, {self.c})"

    def __neg__(self) -> t.Self:
        return self * -1  # type: ignore (bcs __mul__ is added hackily later on)

    def __pos__(self) -> t.Self:
        return self

    def __abs__(self) -> Point:
        return Point(abs(self.r), abs(self.c))

    @classmethod
    def new(cls, v1: T, v2: T) -> t.Self:
        return cls(v1, v2)

    def sqrt(self) -> t.Self:
        """Returns a point whose r and c are the square root of ours.

        Raises a ValueError if this would make a non-integer point.
        """
        r2 = self.r**0.5
        c2 = self.c**0.5
        if r2 != int(r2) or c2 != int(c2):
            raise ValueError(f"{self!r}.sqrt() is non-integral")
        return type(self)(r2, c2)

    # for key in [
    #     "add", "sub", "mul", "matmul", "truediv", "floordiv",
    #     "mod", "pow", "lshift", "rshift", "and", "xor", "or",
    # ]:
    #     fn = key if key not in ['and', 'or'] else f'{key}_'
    #     print(f'''
    #     def __{key}__(self, other):
    #         other = Point.as_point(other)
    #         return self.new(operator.{fn}(self.r, other.r), operator.{fn}(self.c, other.c))

    #     def __r{key}__(self, other):
    #         other = Point.as_point(other)
    #         return self.new(operator.{fn}(other.r, self.r), operator.{fn}(other.c, self.c))
    #     ''')

    def __add__(self, other) -> Point[T]:
        other = Point.as_point(other)
        return self.new(self.r + other.r, operator.add(self.c, other.c))  # type: ignore

    def __radd__(self, other):
        other = Point.as_point(other)
        return self.new(operator.add(other.r, self.r), operator.add(other.c, self.c))  # type: ignore

    def __sub__(self, other):
        other = Point.as_point(other)
        return self.new(operator.sub(self.r, other.r), operator.sub(self.c, other.c))  # type: ignore

    def __rsub__(self, other):
        other = Point.as_point(other)
        return self.new(operator.sub(other.r, self.r), operator.sub(other.c, self.c))  # type: ignore

    def __mul__(self, other):
        other = Point.as_point(other)
        return self.new(operator.mul(self.r, other.r), operator.mul(self.c, other.c))  # type: ignore

    def __rmul__(self, other):
        other = Point.as_point(other)
        return self.new(operator.mul(other.r, self.r), operator.mul(other.c, self.c))  # type: ignore

    def __matmul__(self, other):
        other = Point.as_point(other)
        return self.new(operator.matmul(self.r, other.r), operator.matmul(self.c, other.c))  # type: ignore

    def __rmatmul__(self, other):
        other = Point.as_point(other)
        return self.new(operator.matmul(other.r, self.r), operator.matmul(other.c, self.c))  # type: ignore

    def __truediv__(self, other):
        other = Point.as_point(other)
        return self.new(operator.truediv(self.r, other.r), operator.truediv(self.c, other.c))  # type: ignore

    def __rtruediv__(self, other):
        other = Point.as_point(other)
        return self.new(operator.truediv(other.r, self.r), operator.truediv(other.c, self.c))  # type: ignore

    def __floordiv__(self, other):
        other = Point.as_point(other)
        return self.new(operator.floordiv(self.r, other.r), operator.floordiv(self.c, other.c))  # type: ignore

    def __rfloordiv__(self, other):
        other = Point.as_point(other)
        return self.new(operator.floordiv(other.r, self.r), operator.floordiv(other.c, self.c))  # type: ignore

    def __mod__(self, other):
        other = Point.as_point(other)
        return self.new(operator.mod(self.r, other.r), operator.mod(self.c, other.c))  # type: ignore

    def __rmod__(self, other):
        other = Point.as_point(other)
        return self.new(operator.mod(other.r, self.r), operator.mod(other.c, self.c))  # type: ignore

    def __pow__(self, other):
        other = Point.as_point(other)
        return self.new(operator.pow(self.r, other.r), operator.pow(self.c, other.c))

    def __rpow__(self, other):
        other = Point.as_point(other)
        return self.new(operator.pow(other.r, self.r), operator.pow(other.c, self.c))

    def __lshift__(self, other):
        other = Point.as_point(other)
        return self.new(
            operator.lshift(self.r, other.r), operator.lshift(self.c, other.c)
        )

    def __rlshift__(self, other):
        other = Point.as_point(other)
        return self.new(
            operator.lshift(other.r, self.r), operator.lshift(other.c, self.c)
        )

    def __rshift__(self, other):
        other = Point.as_point(other)
        return self.new(
            operator.rshift(self.r, other.r), operator.rshift(self.c, other.c)
        )

    def __rrshift__(self, other):
        other = Point.as_point(other)
        return self.new(
            operator.rshift(other.r, self.r), operator.rshift(other.c, self.c)
        )

    def __and__(self, other):
        other = Point.as_point(other)
        return self.new(operator.and_(self.r, other.r), operator.and_(self.c, other.c))

    def __rand__(self, other):
        other = Point.as_point(other)
        return self.new(operator.and_(other.r, self.r), operator.and_(other.c, self.c))

    def __xor__(self, other):
        other = Point.as_point(other)
        return self.new(operator.xor(self.r, other.r), operator.xor(self.c, other.c))

    def __rxor__(self, other):
        other = Point.as_point(other)
        return self.new(operator.xor(other.r, self.r), operator.xor(other.c, self.c))

    def __or__(self, other):
        other = Point.as_point(other)
        return self.new(operator.or_(self.r, other.r), operator.or_(self.c, other.c))

    def __ror__(self, other):
        other = Point.as_point(other)
        return self.new(operator.or_(other.r, self.r), operator.or_(other.c, self.c))


class Shape(Point):
    def __str__(self) -> str:
        return f"{self.r}x{self.c}"


def as_shape(shape: Shapeable) -> Shape:
    if isinstance(shape, int):
        return Shape(shape, shape)
    elif isinstance(shape, Indexable):
        return Shape(*shape.shape)
    return Shape(*shape)


class Dir(Point[int]):
    def name(self) -> str:
        if abs(self.r) not in [0, 1] or abs(self.c) not in [0, 1]:
            return ""
        ns = ["n", "", "s"][self.r + 1]
        ew = ["w", "", "e"][self.c + 1]
        return ns + ew

    def __str__(self) -> str:
        return self.name()

    def cw(self, n: int = 1) -> Dir:
        if n > 1:
            return self.cw(n - 1).cw()
        return DIRS[
            dict(n="ne", ne="e", e="se", se="s", s="sw", sw="w", w="nw", nw="n")[
                self.name()
            ]
        ]

    def hflip(self):
        return Dir(-self.r, self.c)

    def vflip(self):
        return Dir(self.r, -self.c)


class _DIRS:
    l = left = w = west = Dir(0, -1)
    r = right = e = east = Dir(0, 1)
    u = up = n = north = Dir(-1, 0)
    d = down = s = south = Dir(1, 0)
    ul = upleft = nw = northwest = u + l
    ur = upright = ne = northeast = u + r
    dl = downleft = sw = southwest = d + l
    dr = downright = se = southeast = d + r
    h = hor = horizontals = (l, r)
    v = ver = verticals = (u, d)
    di = diagonals = (ul, ur, dl, dr)
    o = ortho = h + v
    a = all = ortho + diagonals
    c = center = none = Dir(0, 0)

    def __getitem__(self, key: str) -> Dir:
        return getattr(self, key)

    def __contains__(self, key: str) -> bool:
        return key in dir(self)


directions = DIRS = _DIRS()


def parse_dirs(dirs):
    """
    Generate a set of directions from a string.

    dirs can be a list of tuples, or a comma-separated list of letters
    recognized by parse_dirs. For example, 'r,d' will map to left-to-right and
    top-bottom, while 'h, sw, ne', will map to left-to-right, right-to-left,
    upper-right-to-lower-left, and lower-left-to-lower-right.

    >>> parse_dirs("r, u")
    [Point(0, 1), Point(-1, 0)]
    >>> np.array(parse_dirs(["diagonals", np.array([3,3])]))
    array([[-1, -1],
           [-1,  1],
           [ 1, -1],
           [ 1,  1],
           [ 3,  3]])
    """
    if isinstance(dirs, str):
        dirs = [d.strip() for d in dirs.split(",")]
    chosen = []
    for d in dirs:
        if isinstance(d, str):
            choice = directions[d.lower()]
        else:
            choice = d
        if isinstance(choice, (list, tuple)) and not isinstance(choice, Point):
            chosen.extend(choice)
        else:
            chosen.append(choice)
    return chosen


def indices(shape: Shapeable) -> t.Iterator[Point]:
    return (Point(r, c) for r, c in np.ndindex(*as_shape(shape)))


def index(data: Indexable):
    for p in indices(data):
        yield p, data[p]


def iter_blocks(
    grid: Indexable, n: t.Optional[Shapeable] = None, size: t.Optional[Shapeable] = None
):
    if n is not None and size is not None:
        raise ValueError("Specify n or size, not both.")
    total = as_shape(grid)
    if n is None:
        if size is None:
            raise ValueError("Must specify n or size")
        size = as_shape(size)
        if total % size != (0, 0):
            raise ValueError(f"Cannot split {total} grid into {size} blocks")
        n = total // size
    n = as_shape(n)
    if total % n != (0, 0):
        raise ValueError(f"Cannot split {total} grid into {n} equal blocks")
    size = total // n
    for p in indices(n):
        a = p * size
        b = p * size + size
        yield p, grid[a.r : b.r, a.c : b.c]
