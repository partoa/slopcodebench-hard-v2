class TruthBomb(list):
    def __bool__(self):
        raise ValueError("bad")
def f():
    return TruthBomb()
