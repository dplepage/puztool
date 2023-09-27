class StuffList:
    '''A list of stuff.

    Items should be namedtuples of a common type. StuffList.get(val) will
    return all items for which any tuple field matches val.

    .first(val) returns the first matching item, or None if there isn't
    one; .one(val) returns the single matching item or raises an exception if
    there isn't one.

    __getitem__ is an alias for .one() and __contains__ checks if any item is
    present.
    '''

    def __init__(self, rows, typ):
        self.rows = [typ(*row) for row in rows]
        self.typ = typ
        self.fields = self.typ._fields

    def __contains__(self, term):
        return bool(self.get(term))

    def __iter__(self):
        return iter(self.rows)

    def __getitem__(self, term):
        return self.one(term)

    def get(self, term):
        items = [i for i in self.rows if term in i]
        return items

    def first(self, term):
        items = self.get(term)
        if items:
            return items[0]
        return None

    def one(self, term):
        items = self.get(term)
        n = len(items)
        if n != 1:
            raise ValueError(
                f"Expected exactly one match for {term}, got {len(items)}")
        return items[0]

    def col(self, name):
        return [getattr(x, name) for x in self.rows]
