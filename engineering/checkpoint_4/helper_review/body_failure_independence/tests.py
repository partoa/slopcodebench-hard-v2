cases = [((1,2),3), ((2,3),5)]
for args, exp in cases:
    assert add(*args) == exp
