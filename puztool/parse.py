r'''Tools for parsing free text.

parse_grid, aliased to pg, tries to parse grids sensibly. It will look for
comma-separated or tab-separated lines, then fall back on whitespace-separated
(unless you explicitly provide a `sep` regex); it will reject any guessed
separator that results in a non-rectangular grid. It will also convert strings
to numbers if every cell has a numberable string, and will truncate lines at
'#' unless you set comment=None (or some other comment-start character)

parse_table, aliased to pt, tries to parse tabular data via pandas.read_table.

pg assumes that every line is a new row of the table; it will try to guess what
splitting method within each line makes the most sense. It will split by tabs
if every line contains a tab, by commas if every line contains a comma, by
whitespace if every line contains whitespace, and by character otherwise:

>>> pg("a\tb c\td\nword1\tword2 word3\tword4")
Separating by '\t'
Array is 2 rows x 3 cols of type object
array([['a', 'b c', 'd'],
       ['word1', 'word2 word3', 'word4']], dtype=object)
>>> pg("a\tb, c\td\nword1 word2, word3 word4")
Separating by ', *'
Array is 2 rows x 2 cols of type object
array([['a\tb', 'c\td'],
       ['word1 word2', 'word3 word4']], dtype=object)
>>> pg("a b c d\nword1 word2 word3 word4")
Separating by '\\W+'
Array is 2 rows x 4 cols of type object
array([['a', 'b', 'c', 'd'],
       ['word1', 'word2', 'word3', 'word4']], dtype=object)
>>> pg("abcd\nefgh")
Separating by character
Array is 2 rows x 4 cols of type object
array([['a', 'b', 'c', 'd'],
       ['e', 'f', 'g', 'h']], dtype=object)

Since pg is extremely commonly used in interactive settings, it defaults to
printing the shape of the array and the inferred split method and dtype; these
can be suppressed with quiet=True:

>>> pg("abcd\nefgh", quiet=True)
array([['a', 'b', 'c', 'd'],
       ['e', 'f', 'g', 'h']], dtype=object)

For convenience when pasting, pg will strip leading and trailing blank lines as
well as leading whitespace:

>>> pg("""\t
... \t\ta\tb\tc\td\t\t
... \t\te\tf\tg\th\t\t
... \t""", quiet=True)
array([['a', 'b', 'c', 'd'],
       ['e', 'f', 'g', 'h']], dtype=object)

This can be turned off by explicitly setting 'strip' to any subset of 'udlr'
or 'nsew', and only those directions specified will be stripped (this is the
same as the `dirs` argument to `grids.subrect`):

>>> pg("""\t
... \t\ta\tb\tc\td\t\t
... \t\te\tf\tg\th\t\t
... \t""", quiet=True, strip='ul')
array([['a', 'b', 'c', 'd', None, None],
       ['e', 'f', 'g', 'h', None, None],
       [None, None, None, None, None, None]], dtype=object)

>>> pg("""\t
... \t\ta\tb\tc\td\t\t
... \t\te\tf\tg\th\t\t
... \t""", quiet=True, strip='')
array([[None, None, None, None, None, None, None, None],
       [None, None, 'a', 'b', 'c', 'd', None, None],
       [None, None, 'e', 'f', 'g', 'h', None, None],
       [None, None, None, None, None, None, None, None]], dtype=object)
'''

import io
import re
import funcy as fn
import numpy as np
import pandas as pd
from pandas.io.clipboard import clipboard_get  # type: ignore
from .grids import subrect


def guess_splitter(lines):
    """Make a guess for what regex will split these lines reasonably."""
    if all("\t" in line for line in lines):
        return "\t"
    if all("," in line for line in lines):
        return r", *"
    elif all(re.search(r"\W", line) for line in lines):
        return r"\W+"
    return None


def parse_grid(
    data=None,
    sep=None,
    strip="udlr",
    comment="#",
    empty="",
    ignore_blank=True,
    dtype=None,
    on_empty=None,
    quiet=False,
):
    msg = fn.identity if quiet else print
    if data is None:
        data = clipboard_get()
    lines = data.splitlines()
    # Strip leading blank line (generally from pasting something into triple
    # quotes)
    if lines and lines[0] == "":
        lines = lines[1:]
    if not lines:
        msg("No data to parse.")
        return np.empty((0, 0), dtype=dtype)
    # Strip comments and blank lines
    if comment:
        lines = [re.sub(comment + ".*$", "", line) for line in lines]
    if ignore_blank:
        lines = [line for line in lines if line]
    # Determine splitter and split lines into items
    if sep is None:
        sep = guess_splitter([line for line in lines if line])
    if sep:
        msg(f"Separating by {sep!r}")
        lines = [re.split(sep, line) for line in lines]
    else:
        msg(f"Separating by character")
        lines = [list(line) for line in lines]
    # Pad out shape to rectangular
    lens = [len(line) for line in lines]
    width = max(lens)
    for line in lines:
        if len(line) < width:
            line.extend([""] * (width - len(line)))
    grid = np.array(lines, dtype=object)
    # replace all <empty> values with '' (a missing entry is already empty)
    grid[grid == empty] = ""
    if strip:
        grid = subrect(grid, dirs=strip)
    # Determine dtype
    if dtype is None:
        dtype = object
        if all(re.match(r"^\d+$", d) for d in grid.flat if d):
            dtype = int
        elif all(re.match(r"^\d+\.?\d*$", d) for d in grid.flat if d):
            dtype = float
    # xform coerces items to type
    if dtype is object:
        xform = lambda x: (
            (str(x) if isinstance(x, np.str_) else x) if x != "" else on_empty
        )
    else:
        xform = fn.iffy(dtype, default=on_empty)
        dtype = object if "" in grid.flat and on_empty is None else dtype
    h, w = grid.shape
    result = np.array([[xform(val) for val in line] for line in grid], dtype=dtype)
    msg(f"Array is {h} rows x {w} cols of type {result.dtype}")
    return result


def parse_table(table=None, sep=r"\s+", header=None, conv=None, **kw):
    if table is None:
        table = clipboard_get()
    if isinstance(table, str):
        table = io.StringIO(table)
    if conv is not None:
        kw["converters"] = dict(enumerate(conv))
    kw.setdefault("comment", "#")
    return pd.read_table(table, sep=sep, header=header, **kw)


pt = parse_table


class pg:
    """Alias for parse_grid, with some convenience methods."""

    dots = fn.partial(parse_grid, sep="", empty=".")
    table = parse_table

    def __new__(cls, *args, **kw):
        return parse_grid(*args, **kw)


def test_parse_grid():
    """Test parse_grid with some simple examples."""
    np.testing.assert_array_equal(pg("1 2 3 4 5"), np.array([[1, 2, 3, 4, 5]]))
    np.testing.assert_array_equal(
        pg("1 2 3 4 5a"), np.array([["1", "2", "3", "4", "5a"]])
    )
    np.testing.assert_array_equal(
        pg("""
    1 2 3 4 5 6
    7 8 9 10 11 12
    13 14 15 16 17 18
    """),
        np.arange(18).reshape(3, 6) + 1,
    )
    np.testing.assert_array_equal(
        pg("""
    a b c d e
    f g h i j
    """),
        np.array([["a", "b", "c", "d", "e"], ["f", "g", "h", "i", "j"]]),
    )
    np.testing.assert_array_equal(
        pg("""
    a a b c d e
    f g h i j
    """),
        np.array([["a", "a", "b", "c", "d", "e"], ["f", "g", "h", "i", "j", None]]),
    )
    np.testing.assert_array_equal(
        pg("""
    1 2 3, 4 5 6
    7 8 9, 10 11 12
    """),
        np.arange(12).reshape(2, 6) + 1,
    )
    np.testing.assert_array_equal(
        pg("""
    1 2
    3 4 5 6
    """),
        np.array([[1, 2, None, None], [3, 4, 5, 6]]),
    )


if __name__ == "__main__":
    import doctest

    doctest.testmod()
