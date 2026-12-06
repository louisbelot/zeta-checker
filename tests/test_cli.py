import io
import json
import math
import shutil
import tarfile

import numpy as np
import pytest

from zeta_checker.cli import main


def test_scan_command(fixtures, tmp_path, capsys):
    out = tmp_path / "hatches.json"
    assert main(["scan", str(fixtures / "lean"), "--json", str(out), "--show", "1"]) == 0
    text = capsys.readouterr().out
    assert "2 files" in text and "[critical] sorry" in text
    assert out.exists()


def test_config_command(fixtures, capsys):
    assert main(["config", str(fixtures / "project")]) == 0
    text = capsys.readouterr().out
    assert "toolchain: leanprover/lean4:v4.33.1" in text
    assert "modules matched by no lib: 1" in text and "Stray.Orphan" in text


def test_statements_command(fixtures, capsys):
    assert main(["statements", str(fixtures / "project")]) == 0
    text = capsys.readouterr().out
    assert "imports: Mathlib" in text and "project imports: none" in text
    assert "this is RiemannHypothesis itself" in text
    assert "statement unfolds ZetaZerosOnLine" in text
    assert "only here: `(`; only here: `: ℂ )`" in text
    assert "src/Proof/Shadow.lean:5  def riemannZeta" in text
    assert 'src/Proof/Shadow.lean:9  notation "RiemannHypothesis"' in text


def test_extract_command(tmp_path, capsys):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        info = tarfile.TarInfo("lean/src/A.lean")
        info.size = 5
        tf.addfile(info, io.BytesIO(b"x\ny\n\n"))
    dl = tmp_path / "downloads"
    dl.mkdir()
    (dl / "lean.tar.gz.part01").write_bytes(buf.getvalue())
    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"sources": []}', encoding="utf-8")
    cmd = ["-w", str(tmp_path), "extract", "--manifest", str(manifest)]
    assert main(cmd + ["--list", "--record"]) == 0
    text = capsys.readouterr().out
    assert "1 members: 1 files" in text and "(recorded)" in text
    record = json.loads(manifest.read_text(encoding="utf-8"))["joined"]["lean.tar.gz"]
    assert record["parts"] == 1 and record["size"] == len(buf.getvalue())
    assert main(cmd) == 0
    assert "(matches the manifest)" in capsys.readouterr().out
    assert (tmp_path / "alpoge_lean/lean/src/A.lean").read_bytes() == b"x\ny\n\n"
    record["sha256"] = "0" * 64
    manifest.write_text(json.dumps({"joined": {"lean.tar.gz": record}}), encoding="utf-8")
    assert main(cmd + ["--list"]) == 1
    assert "differs from the manifest" in capsys.readouterr().out


def test_imports_command_splits_hatches(fixtures, tmp_path, capsys):
    project = tmp_path / "project"
    shutil.copytree(fixtures / "project", project)
    scan = tmp_path / "hatches.json"
    assert main(["scan", str(project), "--json", str(scan)]) == 0
    capsys.readouterr()
    out = tmp_path / "imports.json"
    assert main(["imports", str(project), "--hatches", str(scan), "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "import cone of Statements, Main: 3 modules" in text
    body = json.loads(out.read_text(encoding="utf-8"))
    assert body["hatches"]["critical sorry"] == [2, 2]
    assert body["hatches"]["low notation"] == [1, 0]


def test_archive_mode_matches_directory(fixtures, tmp_path, capsys):
    project = fixtures / "project"
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        tf.add(project, arcname="lean")
    (tmp_path / "lean.tar.gz.part01").write_bytes(buf.getvalue())
    stem = str(tmp_path / "lean.tar.gz")
    outs = []
    for extra in ([], ["--archive", stem, "--under", "lean"]):
        out = tmp_path / f"scan{len(outs)}.json"
        assert main(["scan", str(project), "--json", str(out), *extra]) == 0
        body = json.loads(out.read_text(encoding="utf-8"))
        outs.append((body["files"], body["lines"], body["hits"]))
    assert outs[0] == outs[1]
    capsys.readouterr()
    assert main(["imports", str(project), "--archive", stem, "--under", "lean"]) == 0
    assert "import cone of Statements, Main: 3 modules" in capsys.readouterr().out
    assert main(["statements", str(project), "--archive", stem, "--under", "lean"]) == 0
    assert "names traced through 7 files" in capsys.readouterr().out
    assert main(["decls", str(project), "--archive", stem, "--under", "lean"]) == 0
    assert "reached by name from the roots: 7 declarations" in capsys.readouterr().out


def test_decls_command(fixtures, tmp_path, capsys):
    out, svg = tmp_path / "decls.json", tmp_path / "decls.svg"
    args = ["decls", str(fixtures / "project"), "--json", str(out), "--svg", str(svg)]
    assert main(args) == 0
    text = capsys.readouterr().out
    assert "11 declarations in 7 files" in text
    assert "primitive  [2 decls, 7 lines]  src/Main.lean:8" in text
    assert "  Proof.grh  [1 decls, 6 lines]  src/Proof/Core.lean:7" in text
    body = json.loads(out.read_text(encoding="utf-8"))
    assert body["reached"] == 7 and body["folders"]["src/Extra.lean"] == [1, 0]
    assert svg.read_text(encoding="utf-8").startswith("<svg")


def test_decls_start_and_web(fixtures, tmp_path, capsys):
    out = tmp_path / "web.json"
    args = ["decls", str(fixtures / "project"), "--start", "primitive", "--web", str(out)]
    assert main(args) == 0
    assert "roots: 1 declarations in primitive" in capsys.readouterr().out
    body = json.loads(out.read_text(encoding="utf-8"))
    assert body["roots"] == ["primitive"]
    assert body["name"][0] == "primitive" and body["parent"][0] == -1
    assert body["lines"] == [10, 6, 3] and body["refs"] == [[1, 2], [], []]
    assert main(["decls", str(fixtures / "project"), "--start", "nope"]) == 2
    assert "not declared: nope" in capsys.readouterr().err

    web = tmp_path / "web"
    args = ["pages", "--graph", str(out), "--out", str(web), "--graph-source", "https://x/blob/v1"]
    assert main(args) == 0
    page = json.loads((web / "graph.json").read_text(encoding="utf-8"))
    assert page == body | {"source": "https://x/blob/v1"}


def test_manuscript_command(tmp_path, capsys):
    text = tmp_path / "paper.txt"
    text.write_text(
        "--- page 1 ---\n     Lemma 2.1.1.1. Easy.\n     Theorem 2.1.1.2. By Lemma 2.1.1.1 "
        "and Lemma 2.1.1.7.\n--- page 2 ---\nAs in Theorem ??.\n",
        encoding="utf-8",
    )
    (tmp_path / "paper.outline.txt").write_text("Chapter 2  ..  1\n", encoding="utf-8")
    out = tmp_path / "paper.json"
    argv = ["manuscript", str(text), "--index", "--json", str(out), "--main", "2.1.1.2"]
    assert main(argv) == 0
    printed = capsys.readouterr().out
    assert "cone of Theorem 2.1.1.2: 2 of 2 results, longest chain 1" in printed
    assert "cycles among results: 0" in printed
    assert "numbered results: 2" in printed and "  p1  Theorem 2.1.1.2" in printed
    assert "Lemma 2.1.1.7  x1" in printed
    assert "p2:1 [editorial] As in Theorem ??." in printed
    body = json.loads(out.read_text(encoding="utf-8"))
    assert body["edges"] == [["2.1.1.2", "2.1.1.1", 1]]
    assert body["chapters"] == [["Chapter 2", 1, 2]]
    assert body["graph"]["depth"] == 1 and body["graph"]["cone"] == ["2.1.1.1", "2.1.1.2"]


def test_tex_command(fixtures, tmp_path, capsys):
    out = tmp_path / "tex.json"
    paper = fixtures / "tex" / "paper" / "main.tex"
    assert main(["tex", str(paper), "--main", "thm:main", "--json", str(out)]) == 0
    printed = capsys.readouterr().out
    assert "theorem-like environments: 10" in printed
    assert "inputs not read: ../outside" in printed
    assert "main.tex:33          Lemma 2.3  yes    lem:weil" in printed
    assert "cited but not in the bibliography: nobody" in printed
    assert "  Lemma 2.1 -> Lemma 2.2" in printed
    assert "cone of Theorem 1.1: 4 of 10 results, longest chain 1" in printed
    body = json.loads(out.read_text(encoding="utf-8"))
    assert body["graph"]["cycles"] == [["lem:a", "lem:b"]]
    assert body["items"][2]["node"] == "sections/defs.tex:4"
    with pytest.raises(SystemExit, match="lem:nope"):
        main(["tex", str(paper), "--main", "lem:nope"])


def test_criteria_command(capsys):
    assert main(["criteria", "--robin", "6000", "--li", "3", "--baez-duarte", "2"]) == 0
    text = capsys.readouterr().out
    assert "27 exceptions, largest 5040" in text
    assert "\n1  0.023095708966" in text and "\n2  0.289964574" in text


def test_li_command(tmp_path, capsys):
    out = tmp_path / "li.json"
    assert main(["li", "--n", "3", "--zeros", "20", "--certify", "--json", str(out)]) == 0
    assert "lambda_1..lambda_3 certified positive: True" in capsys.readouterr().out
    body = json.loads(out.read_text(encoding="utf-8"))
    assert body[0]["certified"][0].startswith("0.02309570896612103")
    assert body[2]["zeros"]["zeros"] == 20


def test_forms_command(capsys):
    assert main(["forms"]) == 0
    assert "ZetaForms.Robin" in capsys.readouterr().out


def test_colossal_command(tmp_path, capsys):
    png = tmp_path / "robin.png"
    assert main(["colossal", "--limit", "1e5", "--chart", str(png)]) == 0
    text = capsys.readouterr().out
    assert "lowest (e^g loglog N - sigma(N)/N) sqrt(log N) = 0.235680 at log N = 10.9231" in text
    assert png.stat().st_size > 10_000


def test_debruijn_command(capsys):
    args = ["debruijn", "--zeros", "1", "--sum", "20", "--steps", "3"]
    assert main(args + ["--t-min", "-0.05", "--t-max", "0.05"]) == 0
    text = capsys.readouterr().out
    assert "1  28.2694502835  -0.5796305775" in text
    assert "+0.050  28.2404743" in text and "-0.050  28.2984373" in text


def test_criteria_bcf_fit(tmp_path, capsys):
    png = tmp_path / "bcf.png"
    args = [
        "criteria",
        "--robin",
        "100",
        "--li",
        "1",
        "--baez-duarte",
        "60",
        "--bcf-chart",
        str(png),
    ]
    assert main(args) == 0
    text = capsys.readouterr().out
    assert "BCF fit d_N^2 log N = C + c / log N over N >= 6" in text
    assert png.exists()


def test_riesz_command(tmp_path, capsys):
    png = tmp_path / "riesz.png"
    args = ["riesz", "--xmax", "1e5", "--points", "13", "--kmax", "1e5", "--zeros", "8"]
    assert main([*args, "--chart", str(png)]) == 0
    text = capsys.readouterr().out
    assert "Riesz: largest |sum - explicit| / truncation bound" in text
    assert png.exists()


def test_turing_command(tmp_path, capsys):
    png, out = tmp_path / "turing.png", tmp_path / "turing.json"
    args = ["turing", "--height", "1500", "--every", "700", "--chart", str(png), "--json", str(out)]
    assert main(args) == 0
    text = capsys.readouterr().out
    assert "N(1500) = 1069 certified: True" in text
    assert "Rosser's rule holds in every block: True" in text
    assert len(json.loads(out.read_text())["zeros"]) == 1069
    assert png.exists()


def test_explicit_command(tmp_path, capsys):
    png = tmp_path / "explicit.png"
    args = ["explicit", "--height", "1000", "--xmax", "1e4", "--points", "200", "--small", "20"]
    assert main([*args, "--chart", str(png)]) == 0
    text = capsys.readouterr().out
    assert "649 zeros up to height 1000" in text
    assert "inside the bound with the RH tail: True, with beta < 1: True" in text
    assert png.exists()


def test_sharp_command(tmp_path, capsys):
    out = tmp_path / "sharp.json"
    assert main(["sharp", "--limit", "1e5", "--workers", "1", "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "pi-dusart-5: pi(88783) = 8596 by Lucy's method" in text
    assert "holds from 88789" in text
    body = json.loads(out.read_text())
    assert body["pi-rs-1"]["last"] == 17 and body["pi-dusart-5"]["holds"] is False
    assert "pi-dusart-6" not in body


def test_nicolas_command(capsys):
    assert main(["nicolas", "--limit", "1e5"]) == 0
    text = capsys.readouterr().out
    assert "at all 9,592 primorials" in text and "holds True" in text
    assert "largest 4.062836 at p = 317" in text


def test_bias_command(tmp_path, capsys):
    png, out = tmp_path / "bias.png", tmp_path / "bias.json"
    args = ["bias", "--height", "1000", "--xmax", "1e5", "--points", "8", "--scan", "50"]
    args += ["--span", "0.005", "--width", "1e-4", "--workers", "1"]
    assert main([*args, "--chart", str(png), "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "649 zeros up to height 1000" in text
    assert "2 + gamma - log 4 pi" in text
    body = json.loads(out.read_text())
    assert 2.5e-7 < body["density"]["649"] < 2.7e-7
    assert body["decades"][-1]["pi"] == 9592
    assert png.exists()


def trapezoid(y, x):
    return float(np.sum((y[1:] + y[:-1]) * np.diff(x)) / 2)


def test_race_command(tmp_path, capsys):
    png, out, zoom = tmp_path / "race.png", tmp_path / "race.json", tmp_path / "zoom.png"
    args = ["race", "--mod", "4", "--height", "300", "--limit", "2e6", "--points", "200"]
    args += ["--chart", str(png), "--json", str(out), "--region-chart", str(zoom)]
    assert main([*args, "--workers", "1"]) == 0
    text = capsys.readouterr().out
    assert "N(300) = 203 by Turing's method" in text
    assert "delta(4;3,1) = 0.9959" in text
    assert "pi(2e+06) = 148,933" in text
    assert "first lead change at 26,861, prime number 2,946\n" in text
    body = json.loads(out.read_text())
    assert body["regions"][0] == [26861, 26863]
    assert body["ranks"][0] == 2946
    assert round(body["density"], 4) == 0.9959
    assert len(body["explicit"]) == 3
    assert png.exists() and zoom.exists()
    a, b, _ = body["counts"]
    assert body["curve"]["x"][-1] == 2_000_000
    assert body["curve"]["E"][-1] == pytest.approx((b - a) * math.log(2e6) / math.sqrt(2e6))

    assert main(["pages", "--race", str(out), "--out", str(tmp_path / "web")]) == 0
    assert "race4.json" in capsys.readouterr().out
    page = json.loads((tmp_path / "web" / "race4.json").read_text(encoding="utf-8"))
    assert page["first"] == [26861, 2946] and page["clusters"][0][0] == 26861
    assert page["zeros"] == 203 and 0 <= page["excess"] < 1
    u, pdf = np.array(page["law"]["u"]), np.array(page["law"]["pdf"])
    assert len(u) == 401
    assert trapezoid(pdf, u) == pytest.approx(1, abs=2e-3)
    assert trapezoid(pdf[u <= 0], u[u <= 0]) == pytest.approx(1 - page["density"], abs=1e-3)


def test_multirace_command(tmp_path, capsys):
    png, out = tmp_path / "m.png", tmp_path / "m.json"
    args = ["multirace", "--mod", "8", "--height", "300", "--limit", "1e6", "--workers", "1"]
    assert main([*args, "--chart", str(png), "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "against Feuerverger-Martin 2000 (51 published values)" in text
    body = json.loads(out.read_text())
    assert body["published"] < 3e-7
    assert abs(body["sum"] - 1) < 1e-9
    assert body["scan"]["first"]["3571"] == 149
    assert png.exists()


def test_inequity_command(tmp_path, capsys):
    png, out = tmp_path / "i.png", tmp_path / "i.json"
    args = ["inequity", "--qmax", "8", "--height", "150", "--workers", "1"]
    assert main([*args, "--chart", str(png), "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "12 primitive characters with conductor <= 8" in text
    assert "all certified: True" in text
    assert "6 rows with q <= 8" in text and "same set: True" in text
    body = json.loads(out.read_text())
    assert body["table8"] < 1.5e-6
    assert {(r["q"], r["a"]) for r in body["races"]} == {
        (3, 2),
        (4, 3),
        (5, 2),
        (5, 3),
        (7, 3),
        (7, 5),
        (7, 6),
        (8, 3),
        (8, 5),
        (8, 7),
    }
    assert png.exists()

    assert main(["pages", "--inequity", str(out), "--out", str(tmp_path / "web")]) == 0
    page = json.loads((tmp_path / "web" / "inequity.json").read_text(encoding="utf-8"))
    assert [m["q"] for m in page["moduli"]] == [3, 4, 5, 7, 8]
    by_q = {m["q"]: m for m in page["moduli"]}
    assert [r[0] for r in by_q[8]["races"]] == [3, 5, 7] and by_q[8]["rho"] == 4
    exact = {(r["q"], r["a"]): r["delta"] for r in body["races"]}
    for m in page["moduli"]:
        for a, _, delta, *series in m["races"]:
            assert delta == pytest.approx(exact[m["q"], a], abs=1e-7)
            assert len(series) == 4


def test_grh_command(tmp_path, capsys):
    out = tmp_path / "grh.json"
    assert main(["grh", "--qmax", "6", "--height", "60", "--workers", "1", "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "5 primitive characters with 3 <= q <= 6 (3 real, 2 complex), height 60" in text
    assert "certified by Turing's method: 5" in text
    rows = json.loads(out.read_text())
    assert {r["label"] for r in rows} == {"3.1", "4.1", "5.1", "5.2", "5.3"}
    assert all(r["certified"] for r in rows)


def test_dh_command_below_the_first_pair(tmp_path, capsys):
    png, out = tmp_path / "dh.png", tmp_path / "dh.json"
    args = ["dh", "--height", "70", "--every", "5", "--chart", str(png), "--json", str(out)]
    assert main(args) == 0
    text = capsys.readouterr().out
    assert "kappa = 0.284079043840412" in text
    assert "0 zeros right of the line below 70" in text
    assert "Turing deficit at 70: 0" in text
    assert json.loads(out.read_text())["zeros"] == []
    assert png.exists()


def test_classno_command(tmp_path, capsys):
    png, out = tmp_path / "classno.png", tmp_path / "classno.json"
    args = ["classno", "--max", "1000", "--workers", "1", "--chart", str(png), "--json", str(out)]
    assert main(args) == 0
    text = capsys.readouterr().out
    assert "607 fundamental discriminants with |d| <= 1,000 (305 negative, 302 positive)" in text
    assert "within its bound: 607" in text
    assert "3 of 3 counts agree" in text
    rows = {r["d"]: r for r in json.loads(out.read_text())}
    assert rows[-971]["h"] == 15 and rows[316]["narrow"] == 6
    assert png.exists()


def test_realzeros_command(tmp_path, capsys):
    out = tmp_path / "real.json"
    assert main(["realzeros", "--max", "500", "--workers", "1", "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "certified for 306, so no real zeros in (0, 1)" in text
    rows = json.loads(out.read_text())
    assert len(rows) == 306 and all(r["certified"] for r in rows)


def test_lowzeros_command(tmp_path, capsys):
    png, out = tmp_path / "low.png", tmp_path / "low.json"
    args = ["lowzeros", "--min", "400", "--max", "2000", "--workers", "1"]
    assert main([*args, "--chart", str(png), "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "976 real characters chi_d with 400 <= |d| <= 2,000: 5,834 zeros" in text
    assert "fit A + B/log|d| for d > 0" in text
    rows = json.loads(out.read_text())
    assert len(rows) == 976 and all(
        0 < r["x"][0] and r["x"][-1] < 6 and r["x"] == sorted(r["x"]) for r in rows
    )
    assert png.exists()
