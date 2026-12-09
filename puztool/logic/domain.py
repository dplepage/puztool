import abc
import attr
import funcy as fy
from z3 import z3
from typing import Generator

class Domain(abc.ABC):
    @abc.abstractmethod
    def mk(self, name: str) -> z3.ExprRef:
        '''Generate a new domain'''
        raise NotImplementedError()

    @abc.abstractmethod
    def cons(self, vs: list[z3.ExprRef]) -> Generator[z3.ExprRef]:
        '''Given vars from self.mk, return implied constraints on them.'''
        raise NotImplementedError()

    def mk_all(self, *names: str) -> dict[str, z3.ExprRef]:
        return {name: self.mk(name) for name in names}


@attr.s(auto_attribs=True)
class IntDomain(Domain):
    '''A domain of integers between low and high (inclusive)'''
    low: int
    high: int

    def mk(self, name: str) -> z3.ExprRef:
        return z3.Int(name)

    @fy.collecting
    def cons(self, vs: list[z3.ExprRef]) -> Generator[z3.ExprRef]:
        for var in vs:
            yield (var >= self.low) & (var <= self.high)


class BoolDomain(Domain):
    '''A domain of true/false values.'''
    def mk(self, name):
        return z3.Bool(name)

    def cons(self, vs)->Generator[z3.ExprRef]:
        yield from []


@attr.s(auto_attribs=True)
class FixedIntDomain(Domain):
    '''A domain of integers chosen from a fixed list of options.'''
    items: list[int]

    def mk(self, name: str) -> z3.ExprRef:
        return z3.Int(name)

    @fy.collecting
    def cons(self, vs: list[z3.ExprRef]) -> Generator[z3.ExprRef]:
        for var in vs:
            yield z3.Or(*(var==item for item in self.items))
