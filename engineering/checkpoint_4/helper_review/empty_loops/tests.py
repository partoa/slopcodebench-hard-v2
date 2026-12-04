for x in []:
    assert f(x)
for x in range(0):
    assert f(x)
for x in "":
    assert f(x)
while False:
    assert f(0)
