import mpmath
import pytest
from mpmath import iv

from zeta_checker import argument

ZETA = argument.periodic(1, [1])


def contains(enc, z) -> bool:
    return enc.real.a <= z.real <= enc.real.b and enc.imag.a <= z.imag <= enc.imag.b


@pytest.mark.parametrize("s", [0.5 + 14j, 2 + 0j, -1.5 + 3j, 0.25 + 150j])
@pytest.mark.parametrize("a,q", [(1, 1), (1, 3), (2, 3), (4, 7)])
def test_hurwitz_encloses_mpmath(s, a, q):
    enc = argument.hurwitz(iv.mpc(s.real, s.imag), a, q, int(abs(s.imag) / 3.2) + 20)
    ref = complex(mpmath.zeta(s, mpmath.mpf(a) / q))
    assert contains(enc, ref)
    assert float(mpmath.mpf(enc.real.delta)) < 1e-9


def test_box_enclosure_covers_its_points():
    s = iv.mpc(iv.mpf([0.4, 0.45]), iv.mpf([30, 30.05]))
    enc = argument.periodic(4, [0, 1, 0, -1])(s)
    for z in (0.4 + 30j, 0.45 + 30.05j, 0.425 + 30.02j):
        assert contains(enc, complex(mpmath.dirichlet(z, [0, 1, 0, -1])))


def test_winding_counts_zeta_zeros():
    assert argument.winding(ZETA, 0.4, 0.6, 14, 14.3).count == 1
    assert argument.winding(ZETA, 0.4, 0.6, 13, 22).count == 2
    assert argument.winding(ZETA, 0.6, 0.9, 10, 20).count == 0


def test_the_pole_counts_minus_one():
    assert argument.winding(ZETA, 0.9, 1.1, -0.1, 0.1).count == -1


def test_zero_on_the_contour_is_refused():
    with pytest.raises(ValueError, match="vanishes"):
        argument.winding(ZETA, 0.5, 0.6, 14, 15)


def test_locate_isolates_each_zero():
    boxes = argument.locate(ZETA, 0.3, 0.7, 10, 26, 0.05)
    assert [b.count for b in boxes] == [1, 1, 1]
    for b, k in zip(boxes, (1, 2, 3), strict=True):
        g = mpmath.zetazero(k)
        assert b.x0 < 0.5 < b.x1 and b.y0 < float(g.imag) < b.y1
        assert max(b.x1 - b.x0, b.y1 - b.y0) <= 0.05
