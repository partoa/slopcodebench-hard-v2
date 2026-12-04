d = {}
f(d)
assert d == {"a": 1}
d[1] = 2
f(d)
assert d[1] == 2
