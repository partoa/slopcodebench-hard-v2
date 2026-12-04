values = [2, 3]
for x in [0]:
    assert f(values.pop()) == len(values) + 2
