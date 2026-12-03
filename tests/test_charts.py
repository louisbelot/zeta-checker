import pytest

from zeta_checker import criteria

charts = pytest.importorskip("zeta_checker.charts")


def test_baez_duarte_chart(tmp_path):
    out = tmp_path / "d.png"
    charts.baez_duarte(criteria.baez_duarte_float(50), out)
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_bcf_chart(tmp_path):
    out = tmp_path / "b.png"
    G = criteria.gram_matrix(80)
    v = criteria.baez_duarte_bcf(80, G)
    charts.bcf(criteria.baez_duarte_float(80, G), v, (*criteria.log_fit(v, 8), 8), out)
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_bounds_chart(tmp_path):
    from zeta_checker import bounds

    out = tmp_path / "p.png"
    charts.bounds(bounds.scan(10**5), out)
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_sharp_chart(tmp_path):
    from zeta_checker import sharp

    out = tmp_path / "s.png"
    charts.sharp(sharp.scan(10**5), out)
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_nicolas_chart(tmp_path):
    from zeta_checker import nicolas

    out = tmp_path / "n.png"
    charts.nicolas(nicolas.scan(10**5), out)
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
