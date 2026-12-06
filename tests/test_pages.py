import numpy as np

from zeta_checker import pages


def test_offset_recovers_a_fit():
    x = np.geomspace(1e3, 1e9, 500)
    pred = np.sin(np.log(x))
    assert pages.offset(x, pred + 2 / np.log(x) + 0.03, pred) == [2.0, 0.03]


def test_thin_keeps_ends():
    assert pages.thin(list(range(10)), 4) == [0, 3, 6, 9]
    assert pages.thin([1, 2], 5) == [1, 2]
