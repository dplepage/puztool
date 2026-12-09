from dataclasses import dataclass


@dataclass
class Letter:
    s: str
    vert: bool = False


mapping = {
    'A': Letter('v'),
    'B': Letter('>'),
    'C': Letter('^'),
    'D': Letter('<'),
    'E': Letter('vv'),
    'F': Letter('>v'),
    'G': Letter('^v'),
    'H': Letter('<v'),
    'I': Letter('v>'),
    'J': Letter('>>'),
    'K': Letter('^>'),
    'L': Letter('<>'),
    'M': Letter('v^'),
    'N': Letter('>^'),
    'O': Letter('^^'),
    'P': Letter('<^'),
    'Q': Letter('v<'),
    'R': Letter('><'),
    'S': Letter('^<'),
    'T': Letter('<<'),
    'U': Letter('vv', False),
    'V': Letter('v>', False),
    'W': Letter('v^', False),
    'X': Letter('v<', False),
    'Y': Letter('>v', False),
    'Z': Letter('>>', False),
    '0': Letter('>^', False),
    '1': Letter('><', False),
    '2': Letter('^v', False),
    '3': Letter('^>', False),
    '4': Letter('^^', False),
    '5': Letter('^<', False),
    '6': Letter('<v', False),
    '7': Letter('<>', False),
    '8': Letter('<^', False),
    '9': Letter('<<', False),
}
