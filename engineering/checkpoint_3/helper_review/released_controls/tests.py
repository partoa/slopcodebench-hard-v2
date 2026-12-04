# expect_stdout: "called\n"
assert 3 == f(3)
# expect_stdout: "called\n"
assert f(3) in [1, 2, 3]
# expect_stdout: "called\n"
assert 3 in f([1, 3])
# expect_stdout: "called\n"
assert sorted(f([3, 1, 2]))[0] + 2 == 3
# expect_stdout: "called\n"
assert [f(1)] * 2 == [1, 1]
# expect_stdout: "called\n"
assert 0 < f(1) < 2
# expect_stdout: "called\n"
assert False or f(1)
