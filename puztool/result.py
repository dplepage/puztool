import typing as t
import attrs

"""
Basic idea:

A Result is a pair of (value, provenance), where provenance is a list of
ProvEntry objects indicating where this value came from.



Brainstorm: list provenance vs dict provenance


gridsearch(somegrid)
 Result("word", [FromGrid(start=(1,1), end=(4,4)),])
 or Result("word", {'start':(1,1), 'end':(4,4)})

gridsearch(somegrid) | rotate(-1) | caesar(2) | lists.ukmac

In list mode, we get items like:
"word", [FromGrid(somegrid, (1,1), (4,4)), Rotate('bump', -1), Shift('umpb', 2) ]

and if we defined rotate/shift in a way that didn't handle provenance well, it would look more like

"word", [FromGrid(somegrid, (1,1), (4,4)), FromWord('bump'), FromWord('umpb') ]

If we did it dictwise, it would be more like

"word", {"start":(1,1), "end":(4,4), "rotate": 'bump', 'shift':'umpb'} which is
 nice from a "find the start and end" point of view but worse from
 an "understand how we got here" point of view

result.Find(FromGrid).start vs. result.provenance['start']

Certainly it's nice not to have to define different classes for every
transform - it's a pain to have FromRotate, FromShift, etc. but those could
also be e.g. FromFunc('bump', rotate, 1)

Having classes makes it a pain to define ad hoc ones, e.g.

@modifier
def add_aka(w):
    for c in range(len(w.val)-1):
        yield w.extend(w.val[:c]+'aka'+w.val[c+1:], f'add_aka_{c}')

vs

class AddAKA(ProvEntry):
    offset: int

@modifier
def add_aka(w):
    for c in range(len(w.val)-1):
        yield w.extend(w.val[:c]+'aka'+w.val[c+1:], AddAKA(w.val, c))


Maybe result should have a .apply that applies a fn? How does that work with
add_aka, though? need to know that it's add_aka(n) for each of multiple
outputs. You'd need add_aka to do something like

@result_modifier
def add_aka(s):
    for c in range(len(s)-1):
        yield s[:c] + 'aka' + s[c+1:], c

and then the modifier helper turns that into taking each result, applying
add_aka to its val, and yielding r.extend(newval, FromFunc(oldval, add_aka,
args))

@modifier
def rotate(w, i):
    yield w[i:] + w[:i]

Ideally the above turns into

return r.extend(r.val[i:]+r.val[:i], FromFunc(r.val, rotate, 1))

but rotate(1) already has this baked in, sort of.


also can't distinguish between args to rotate and index of add_aka

Maybe instead it's FromFunc(oldval, fn, args) and FromMultiFunc(oldval, index,
fn, args)? We lose the ability for the fn to yield the indicator itself, but
gain some simplicity in that add_aka can just be

@result_modifier
def add_aka(s):
    for c in range(len(s)-1):
        yield s[:c]+'aka'+s[c+1:]

and the rest gets handled for us.


Maybe the provenance should actually have the words baked in?

e.g. instead of

[FromGrid(g, s, e), FromFn('bump', rotate, -1), FromFn('umpb', Shift, 2)]

it's
[FromGrid(g,s,e), 'bump', Fn(rotate, -1), 'umpb', Fn(shift, 2), 'word']

then .val is always just the last entry in the chain

Could also be

[FromGrid(g,s,e), Fn(rotate, -1), Fn(shift, 2)]
['bump', 'umpb', 'word']

i.e. two separate lists. That probably makes more sense. Or it's a list of
(operation, result) pairs.

Hmm. How do we tell whether a modifier splits the chain or not without
exhausting it? I guess we just iterate it twice and see if there's a second.
The downside is that if for some reason there's randomly only one then we won't
know about it, but I think that's ok. Maybe there's an implicit index=0 on all
FromFunc entries.


So that means rotate(1) should return a ResultModifier that understands it
should annotate with (rotate, 1). I think that's doable.

So now a result is a list of (operation, value) pairs.

result.val is result.pairs[-1].val

Sources could also be automatically pulled in?

e.g. if you use a list as a source, your source op is FromList(l, i) or
something like that?

Then fns that have more complex needs can return explicit ProvEntry objects,
like FromGrid.

Maybe same deal from modifiers - a fn that just returns a new string becomes a
plain FromFn modifier, while a fn that returns (val, provenance) gets added
directly to provenance
"""

Provenance = t.Tuple["ProvEntry", ...]
_Proviter = t.Iterable["ProvEntry"]


class ProvEntry:
    """Base class for provenances."""

    @classmethod
    def find(cls, res: Result) -> Provenance:
        return tuple(p for p in res.provenance if isinstance(p, cls))

    @staticmethod
    def ensure(p: t.Any) -> ProvEntry:
        """Wrap p in a ProvEntry, if it isn't one already."""
        if isinstance(p, ProvEntry):
            return p
        if isinstance(p, str):
            return Label(p)
        if p is None:
            return FromSrc()
        return FromValue(p)


@attrs.define()
class FromSrc(ProvEntry):
    pass

@attrs.define()
class FromValue(ProvEntry):
    val: t.Any
    def __str__(self)->str:
        return str(self.val)

@attrs.define()
class FromFn(ProvEntry):
    fn: t.Callable
    args: tuple[t.Any, ...]
    kwargs: dict[str, t.Any]
    index: int

    def __str__(self):
        args = [repr(a) for a in self.args] + [f'{k}={v!r}' for (k,v) in self.kwargs.items()]
        argstr = ', '.join(args)
        idx = f'[{self.index}]' if self.index > 0 else ''
        return f"{self.fn.__name__}({argstr}){idx}"

@attrs.define()
class Label(ProvEntry):
    text: str

    def __str__(self)->str:
        return self.text

T = t.TypeVar("T")

import dataclasses
# @attrs.define()
@dataclasses.dataclass
class Result(t.Generic[T]):
    """A value plus some indication of where it came from.

    This is useful for e.g. a function to find words in a grid - it can return
    the words but also tell you where in the grid it found each word.
    """

    history: tuple[T, ...] = attrs.field(factory=tuple)
    provenance: tuple[ProvEntry, ...] = attrs.field(factory=tuple)

    @property
    def val(self)->T:
        return self.history[-1]

    @property
    def source(self):
        return self.provenance[0]

    @classmethod
    def make(cls, value: T, source: t.Any) -> Result[T]:
        return cls(history=(value,), provenance=(ProvEntry.ensure(source),))

    @classmethod
    def ensure(cls, value: t.Union[T, Result[T]]) -> Result[T]:
        if isinstance(value, Result):
            return value
        return cls.make(value, None)

    def extend(self, new_val: t.Any, new_prov: t.Any=None) -> "Result[T]":
        history = self.history
        provenance = self.provenance
        if new_prov is None:
            history = history[:-1]+(new_val,)
        else:
            history = history + (new_val,)
            provenance =  provenance + (ProvEntry.ensure(new_prov),)
        return Result(history=history, provenance=provenance)

    def __repr__(self) -> str:
        return f"<{self.val}, {', '.join(str(p) for p in self.provenance)}>"

    def __str__(self) -> str:
        return f"<{self.val}>"

    def __format__(self, fmt: str) -> str:
        return f"{self.val:{fmt}}"


ResultStream = t.Iterable[Result[T]]
ResultOr = Result[T] | T
ModifierStream = t.Iterable[ResultOr[T]]

def val(item:ResultOr[T])-> T:
    """Unwrap an item that may or may not be a Result."""
    if isinstance(item, Result):
        return item.val
    return item
