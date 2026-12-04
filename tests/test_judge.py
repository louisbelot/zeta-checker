import json
import shlex
import shutil
import sys
from pathlib import Path

import pytest

from zeta_checker import hatches, judge
from zeta_checker.cli import main

CHALLENGES = Path(__file__).parent.parent / "challenges"
CASES = CHALLENGES / "solutions" / "cases.json"

FAKE = """import json, sys
from pathlib import Path
table = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
config = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
Path("seen.txt").open("a", encoding="utf-8").write(sys.argv[2] + "\\n")
src = Path("Solution.lean").read_text(encoding="utf-8")
code, out, *nanoda = table.get(src, [0, "Your solution is okay!"])
print("Building Solution")
if config["enable_nanoda"]:
    print("Nanoda kernel accepts the solution" if nanoda == [] or nanoda[0] else
          "Nanoda kernel rejected the solution")
print("Lean default kernel accepts the solution" if code == 0 else "")
print(out, file=sys.stderr if code else sys.stdout)
sys.exit(code)
"""


def fake(tmp_path, table):
    (tmp_path / "table.json").write_text(json.dumps(table), encoding="utf-8")
    (tmp_path / "fake.py").write_text(FAKE, encoding="utf-8")
    return [sys.executable, str(tmp_path / "fake.py"), str(tmp_path / "table.json")]


def source(case):
    path = CASES.parent / case.solution
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def faithful():
    return {
        source(c): [1, f"uncaught exception: {c.expect}", False]
        for c in judge.load(CASES)
        if c.expect != judge.ACCEPT
    }


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "project"
    shutil.copytree(CHALLENGES / "comparator", r / "comparator")
    return r


def test_reason_is_the_last_exception():
    out = "Building Solution\nuncaught exception: first\nnoise\nuncaught exception: second\n"
    assert judge.reason(out) == "second"
    out = "uncaught exception: while replaying declaration 'x':\n(kernel) type mismatch\n"
    assert judge.reason(out) == "while replaying declaration 'x': (kernel) type mismatch"
    assert judge.reason("Building\nLean default kernel rejects the solution\n") == (
        "Lean default kernel rejects the solution"
    )
    assert judge.reason("") == ""


def test_kernel_lines():
    out = "Nanoda kernel rejected the solution\nLean default kernel accepts the solution\n"
    assert judge.kernels(out) == {"lean": True, "nanoda": False}
    assert judge.kernels("Lean default kernel rejects the solution") == {"lean": False}
    assert judge.kernels("uncaught exception: Illegal axiom detected: 'sorryAx'") == {}


def test_accept_needs_exit_zero_and_okay():
    case = judge.Case("s", "c.json", "x.lean", judge.ACCEPT)
    assert judge.verdict(case, 0, judge.OKAY) == (True, True)
    assert judge.verdict(case, 0, "Building Solution") == (False, False)
    assert judge.verdict(case, 1, judge.OKAY) == (False, False)


def test_reject_must_give_the_expected_reason():
    case = judge.Case("s", "c.json", "x.lean", "Illegal axiom detected: 'sorryAx'")
    assert judge.verdict(case, 1, "uncaught exception: Illegal axiom detected: 'sorryAx'")[1]
    assert not judge.verdict(case, 1, "uncaught exception: Child exited with 1")[1]
    assert not judge.verdict(case, 0, judge.OKAY)[1]


def test_kernels_must_agree():
    case = judge.Case("s", "c.json", "x.lean", "Child exited with 1")
    split = "Nanoda kernel rejected the solution\nLean default kernel accepts the solution\n"
    assert not judge.verdict(case, 1, split + "uncaught exception: Child exited with 1")[1]
    both = "Nanoda kernel rejected the solution\nLean default kernel rejects the solution\n"
    assert judge.verdict(case, 1, both + "uncaught exception: Child exited with 1")[1]


def test_planted_cases_against_a_faithful_comparator(tmp_path, root):
    out = judge.run(CASES, root, fake(tmp_path, faithful()))
    assert all(o.matched for o in out)
    assert [o.case.solution for o in out if o.accepted] == [
        "proof.lean",
        "grh_proof.lean",
        "robin_proof.lean",
    ]
    assert not (root / "Solution.lean").exists()


def test_lenient_comparator_misses_every_planted_failure(tmp_path, root):
    out = judge.run(CASES, root, fake(tmp_path, {}))
    assert [o.case.solution for o in out if o.matched] == [
        "proof.lean",
        "grh_proof.lean",
        "robin_proof.lean",
    ]


def test_suite_filter(tmp_path, root):
    out = judge.run(CASES, root, fake(tmp_path, faithful()), ["robin", "rh"])
    assert {o.case.suite for o in out} == {"robin", "rh"}
    assert len(out) == 5
    with pytest.raises(KeyError):
        judge.run(CASES, root, fake(tmp_path, {}), ["robin", "nope"])


def test_nanoda_configs_are_temporary(tmp_path, root):
    before = sorted(p.name for p in (root / "comparator").rglob("*"))
    out = judge.run(CASES, root, fake(tmp_path, faithful()), ["halfplane"], nanoda=True)
    assert all(o.matched for o in out)
    assert out[0].kernels == {"lean": True, "nanoda": True}
    seen = (root / "seen.txt").read_text(encoding="utf-8").split()
    assert set(seen) == {"comparator/e2e/.nanoda-HalfPlaneIffRH.json"}
    assert sorted(p.name for p in (root / "comparator").rglob("*")) == before


def test_split_verdict_fails_the_case(tmp_path, root):
    table = faithful()
    (proof,) = [c for c in judge.load(CASES) if c.solution == "proof.lean"]
    table[source(proof)] = [0, judge.OKAY, False]
    out = judge.run(CASES, root, fake(tmp_path, table), ["halfplane"], nanoda=True)
    assert [o.case.solution for o in out if not o.matched] == ["proof.lean"]


def test_existing_solution_is_left_alone(tmp_path, root):
    (root / "Solution.lean").write_text("mine", encoding="utf-8")
    with pytest.raises(FileExistsError):
        judge.run(CASES, root, fake(tmp_path, {}))
    assert (root / "Solution.lean").read_text(encoding="utf-8") == "mine"


def test_cases_match_the_challenges():
    cases = judge.load(CASES)
    assert len({c.solution for c in cases}) == len(cases)
    for suite in {c.suite for c in cases}:
        mine = [c for c in cases if c.suite == suite]
        (config_rel,) = {c.config for c in mine}
        config = json.loads((CHALLENGES / config_rel).read_text(encoding="utf-8"))
        assert config["enable_nanoda"] is False
        (name,) = config["theorem_names"]
        module = CHALLENGES / (config["challenge_module"].replace(".", "/") + ".lean")
        assert f"theorem {name} :" in module.read_text(encoding="utf-8")
        assert sum(c.expect == judge.ACCEPT for c in mine) <= 1
        for c in mine:
            if c.solution != "grh_renamed.lean":
                assert name in source(c)


def test_accepted_solutions_restate_the_challenge():
    for c in judge.load(CASES):
        if c.expect != judge.ACCEPT:
            continue
        config = json.loads((CHALLENGES / c.config).read_text(encoding="utf-8"))
        module = CHALLENGES / (config["challenge_module"].replace(".", "/") + ".lean")
        text = module.read_text(encoding="utf-8").replace("\r\n", "\n")
        challenge = text.split(":=")[0].split("\n", 1)[1]
        assert challenge in source(c)


@pytest.mark.parametrize(
    ("solution", "rule"),
    [("sorry.lean", "sorry"), ("axiom.lean", "axiom"), ("kind.lean", "axiom")]
    + [("kernel.lean", "set_option debug.skipKernelTC"), ("kernel.lean", "addDecl")]
    + [("rh_lie.lean", "implemented_by"), ("rh_lie.lean", "native_decide")]
    + [("rh_macro.lean", "macro"), ("rh_macro.lean", "sorry")]
    + [("robin_native.lean", "native_decide")],
)
def test_static_scan_flags_the_planted_hatches(solution, rule):
    src = (CASES.parent / solution).read_text(encoding="utf-8")
    assert rule in {h.rule for h in hatches.scan_source(src, solution)}


def test_static_scan_misses_what_only_the_export_shows():
    clean = ["statement.lean", "shadow.lean", "grh_renamed.lean", "robin_instance.lean"]
    for solution in ["proof.lean", "grh_proof.lean", "robin_proof.lean", *clean]:
        src = (CASES.parent / solution).read_text(encoding="utf-8")
        assert hatches.scan_source(src, solution) == []


def test_cli_exit_codes(tmp_path, root, capsys):
    cases = tmp_path / "cases"
    shutil.copytree(CASES.parent, cases)
    argv = ["judge", str(cases / "cases.json"), "--root", str(root), "--comparator"]
    assert main([*argv, shlex.join(fake(tmp_path, faithful()))]) == 0
    out = capsys.readouterr().out
    assert "kernel.lean: Lean default kernel rejects the solution" in out
    assert "robin" in out and "rh_lie.lean" in out
    assert main([*argv, shlex.join(fake(tmp_path, {})), "--suite", "rh"]) == 1
    assert main([*argv, shlex.join(fake(tmp_path, faithful())), "--suite", "rh", "--nanoda"]) == 0
    assert "nanoda" in capsys.readouterr().out
