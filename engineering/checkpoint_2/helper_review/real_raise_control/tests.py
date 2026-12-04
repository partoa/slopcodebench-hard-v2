try:
    f()
    assert False
except ValueError as e:
    assert "bad" in str(e)
