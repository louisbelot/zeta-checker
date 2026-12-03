import math

import numpy as np
import pytest

from zeta_checker import bounds, sharp


@pytest.fixture(scope="module")
def run():
    return sharp.scan(10**6, seg=1 << 16)


def theta_before(x):
    return math.fsum(math.log(p) for p in bounds.primes_upto(x - 1))


@pytest.mark.parametrize(
    "name,start",
    [
        ("pi-rs-1", 17),
        ("pi-rs-3", 59),
        ("pi-rs-5", 67),
        ("theta-rs-2", 41),
        ("theta-rs-4", 563),
        ("pi-dusart-1", 599),
        ("pi-dusart-3", 5393),
        ("theta-eta3-10", 32321),
        ("theta-schoenfeld", 599),
        ("pi-schoenfeld", 2657),
        ("psi-lee-nosal", 101),
        ("theta-lee-nosal", 2657),
        ("psi-buthe", 11),
    ],
)
def test_stated_thresholds_are_sharp(run, name, start):
    ck = run.checks[name]
    assert ck.last == start and ck.tight and ck.holds


def test_upper_threshold_inside_a_gap(run):
    ck = run.checks["pi-dusart-4"]
    assert 60183 < ck.last < 60184 and ck.tight and ck.holds


def test_schoenfeld_psi_holds_from_59(run):
    ck = run.checks["psi-schoenfeld"]
    assert ck.last == 59 and ck.tight is False and ck.holds


def test_constants_are_attained_where_the_papers_say(run):
    ck = run.checks["pi-rs-2"]
    assert ck.worst_at == 113 and ck.cstar == pytest.approx(30 * math.log(113) / 113, rel=1e-14)
    ck = run.checks["pi-dusart-2"]
    L = math.log(1627)
    assert ck.worst_at == 1627
    assert ck.cstar == pytest.approx((258 * L / 1627 - 1) * L, rel=1e-13)
    ck = run.checks["theta-eta1-1.2323"]
    assert ck.worst_at == 11
    assert ck.cstar == pytest.approx((11 - theta_before(11)) * math.log(11) / 11, rel=1e-13)
    psi113 = math.fsum(
        math.log(p) * int(math.log(113) / math.log(p))
        for p in range(2, 114)
        if all(p % d for d in range(2, p))
    )
    ck = run.checks["psi-rs-1"]
    assert ck.worst_at == 113 and ck.cstar == pytest.approx(psi113 / 113, rel=1e-13)


def test_every_catalogued_bound_holds_from_its_threshold(run):
    failing = {n for n, ck in run.checks.items() if ck.ineq.start <= 10**6 and not ck.holds}
    assert failing == {"pi-dusart-5"}


def test_dusart_lower_bound_fails_until_88789(run):
    ck = run.checks["pi-dusart-5"]
    assert ck.last == 88789 and ck.cstar < 2
    i = ck.ineq
    n = int((bounds.primes_upto(88788) <= 88788).sum())
    assert n == 8596
    assert i.g(np.array([88783.0]))[0] > n and i.g(np.array([88782.5]))[0] < n


def test_a_constant_just_below_the_sup_is_caught():
    i = sharp.Ineq("t", "pi", "upper", 1.25505, 1, "", sharp.ZERO, sharp.xlog(0, 1))
    ck = sharp.scan(10**4, [i]).checks["t"]
    assert not ck.holds and ck.last > 113


def test_upto_stops_the_check():
    i = sharp.Ineq("t", "psi", "abs", 0.5, 11, "", sharp.IDENT, sharp.buthe, None, 1000)
    ck = sharp.scan(10**5, [i]).checks["t"]
    assert ck.worst_at <= 1000 and ck.last <= 1000


def test_floors_make_every_bound_increasing():
    x = np.geomspace(1, 1e12, 200_001)
    for i in sharp.CATALOG:
        if i.a is sharp.li_exact:
            continue
        xs = x[x >= sharp.floor(i)]
        for c in (i.c, -i.c) if i.side == "abs" else (i.c,):
            assert np.all(np.diff(i.g(xs, c)) >= 0), i.name


def test_prime_counts(run):
    assert run.totals == pytest.approx(sharp.scan(10**6).totals, rel=1e-13)
    assert run.totals["pi"] == 78498


def test_workers_give_the_same_answer():
    a = sharp.scan(10**6, seg=1 << 14)
    b = sharp.scan(10**6, seg=1 << 14, workers=2)
    assert a.totals == b.totals
    for n, ck in a.checks.items():
        *head, bins = ck.state()
        assert head == pytest.approx(b.checks[n].state()[:-1], nan_ok=True)
        assert bins == pytest.approx(b.checks[n].bins)
        assert ck.tight == b.checks[n].tight


def test_buthe_range_solves_the_condition():
    for T in (1e4, sharp.PLATT_2017, sharp.PLATT_TRUDGIAN_2021):
        x = sharp.buthe_range(T)
        assert 4.92 * math.sqrt(x / math.log(x)) == pytest.approx(T, rel=1e-13)
    assert 1.8e21 < sharp.buthe_range(sharp.PLATT_2017) < 2.0e21


@pytest.mark.parametrize(
    "n,want", [(0, 0), (1, 0), (2, 1), (100, 25), (10**6, 78498), (10**9, 50847534)]
)
def test_prime_count_by_lucy(n, want):
    assert sharp.prime_count(n) == want


def test_prime_count_against_the_sieve():
    P = bounds.primes_upto(5000)
    for n in range(2, 5000, 37):
        assert sharp.prime_count(n) == int((P <= n).sum())


def test_witness_confirms_both_dusart_failures():
    n, g = sharp.witness(sharp.BY_NAME["pi-dusart-5"], 88783)
    assert n == 8596 and g > n
    n, g = sharp.witness(sharp.BY_NAME["pi-dusart-6"], 2_953_652_287)
    assert n == 142_325_757 and g < n
