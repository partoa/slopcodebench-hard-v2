a = []
b = a
r = bump(a)
# expect_stdout: "tick\n"
assert a == [1]
# expect_stdout: "tick\n"
assert r is a
bump(b)
assert b == [1, 1]
# expect_stdout: "tick\ntick\n"
for i in range(2):
    bump(a)
    assert len(a) == 3 + i
    assert a is b
