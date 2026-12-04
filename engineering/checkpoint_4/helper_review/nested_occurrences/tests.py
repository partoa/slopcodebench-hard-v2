outer_cases = [[1, 2], []]
for case in outer_cases:
    for x in case:
        assert f(x) > 0
