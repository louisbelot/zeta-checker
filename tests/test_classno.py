import math

import pytest

from zeta_checker import classno, lfunc


def pell(d):
    for u in range(1, 10**5):
        for k in (-4, 4):
            t = math.isqrt(d * u * u + k)
            if t * t == d * u * u + k:
                return math.log((t + u * math.sqrt(d)) / 2), k // 4


def test_fundamentals_small():
    ds = classno.fundamentals(30)
    assert sorted(ds) == [
        -24,
        -23,
        -20,
        -19,
        -15,
        -11,
        -8,
        -7,
        -4,
        -3,
        5,
        8,
        12,
        13,
        17,
        21,
        24,
        28,
        29,
    ]


def test_fundamentals_match_definition():
    assert classno.fundamentals(3000) == [
        d for m in range(3, 3001) for d in (-m, m) if lfunc.fundamental(d)
    ]


def test_heegner():
    ones = [d for d in classno.fundamentals(2000) if d < 0 and len(classno.definite(d)) == 1]
    assert sorted(ones) == [-163, -67, -43, -19, -11, -8, -7, -4, -3]


def test_reduced_definite_forms():
    assert classno.definite(-23) == [(1, 1, 6), (2, -1, 3), (2, 1, 3)]
    assert classno.definite(-20) == [(1, 0, 5), (2, 2, 3)]
    assert len(classno.definite(-84)) == 4


def test_rho_keeps_forms_reduced():
    for d in (12, 60, 229, 316, 904, 1001, 4093):
        forms = set(classno.indefinite(d))
        assert forms and all(classno.rho(f, d) in forms for f in forms)
        assert all(b * b - 4 * a * c == d for a, b, c in forms)


def test_regulator_against_pell():
    for d in (5, 8, 12, 13, 17, 21, 24, 28, 29, 33, 40, 41, 60, 61, 229, 316):
        R, k = classno.regulator(d)
        logeps, norm = pell(d)
        assert R == pytest.approx(logeps, rel=1e-13)
        assert (-1) ** k == norm


@pytest.mark.parametrize(
    ("d", "h", "narrow"),
    [
        (5, 1, 1),
        (12, 1, 2),
        (40, 2, 2),
        (60, 2, 4),
        (65, 2, 2),
        (229, 3, 3),
        (316, 3, 6),
        (904, 8, 8),
        (-3, 1, 1),
        (-23, 3, 3),
        (-1555, 4, 4),
        (-3299, 27, 27),
    ],
)
def test_class_numbers(d, h, narrow):
    c = classno.check(d)
    assert (c.h, c.narrow) == (h, narrow)
    assert c.ok and c.bound < 1e-8
    assert abs(c.L1 - c.smooth) < 1e-12


def test_watkins_counts():
    rows = [classno.check(d) for d in classno.fundamentals(1000) if d < 0]
    assert all(c.ok for c in rows)
    small = classno.counts(rows)
    assert {h: small[h] for h in (1, 2, 3)} == {h: classno.WATKINS[h][0] for h in (1, 2, 3)}
