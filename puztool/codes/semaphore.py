from typing import NamedTuple


@dataclass
class Letter(NamedTuple):
    d1: str
    d2: str


def hflip(dir):
    return dir.replace('e', '*').replace('w', 'e').replace('*', 'w')


def vflip(dir):
    return dir.replace('n', '*').replace('s', 'n').replace('*', 's')


def cw(dir):
    return dict(
        n='ne',
        ne='e',
        e='se',
        se='s',
        s='sw',
        sw='w',
        w='nw',
        nw='n'
    )[dir]


semaphore_map = {
    'A': ('s', 'sw'),
    'B': ('s', 'w'),
    'C': ('s', 'nw'),
    'D': ('s', 'n'),
    'E': ('s', 'ne'),
    'F': ('s', 'e'),
    'G': ('s', 'se'),
    'H': ('sw', 'w'),
    'I': ('sw', 'nw'),
    'J': ('n', 'e'),
    'K': ('sw', 'n'),
    'L': ('sw', 'ne'),
    'M': ('sw', 'e'),
    'N': ('sw', 'se'),
    'O': ('w', 'nw'),
    'P': ('w', 'n'),
    'Q': ('w', 'ne'),
    'R': ('w', 'e'),
    'S': ('w', 'se'),
    'T': ('nw', 'n'),
    'U': ('nw', 'ne'),
    'V': ('n', 'se'),
    'W': ('ne', 'e'),
    'X': ('ne', 'se'),
    'Y': ('nw', 'e'),
    'Z': ('se', 'e'),
}
