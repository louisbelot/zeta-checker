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
src = Path("Solution.lean").read_text(encoding="utf-8")
code, out = table.get(src, [0, "Your solution is okay!"])
print("Building Solution")
print(out, file=sys.stderr if code else sys.stdout)
sys.exit(code)
"""


def fake(tmp_path, table):
    (tmp_path / "table.json").write_text(json.dumps(table), encoding="utf-8")
    (tmp_path / "fake.py").write_text(FAKE, encoding="utf-8")
    return [sys.executable, str(tmp_path / "fake.py"), str(tmp_path / "table.json")]


def faithful(tmp_path):
    _, cases = judge.load(CASES)
    table = {}
    for c in cases:
        src = (CASES.parent / c.solution).read_text(encoding="utf-8")
        if c.expect != judge.ACCEPT:
            table[src] = [1, f"uncaught exception: {c.expect}"]
    return table


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "project"
    r.mkdir()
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


def test_accept_needs_exit_zero_and_okay():
    case = judge.Case("x.lean", judge.ACCEPT)
    assert judge.verdict(case, 0, judge.OKAY) == (True, True)
    assert judge.verdict(case, 0, "Building Solution") == (False, False)
    assert judge.verdict(case, 1, judge.OKAY) == (False, False)


def test_reject_must_give_the_expected_reason():
    case = judge.Case("x.lean", "Illegal axiom detected: 'sorryAx'")
    assert judge.verdict(case, 1, "uncaught exception: Illegal axiom detected: 'sorryAx'")[1]
    assert not judge.verdict(case, 1, "uncaught exception: Child exited with 1")[1]
    assert not judge.verdict(case, 0, judge.OKAY)[1]


def test_planted_cases_against_a_faithful_comparator(tmp_path, root):
    out = judge.run(CASES, root, fake(tmp_path, faithful(tmp_path)))
    assert all(o.matched for o in out)
    assert [o.accepted for o in out].count(True) == 1
    assert not (root / "Solution.lean").exists()


def test_lenient_comparator_misses_every_planted_failure(tmp_path, root):
    out = judge.run(CASES, root, fake(tmp_path, {}))
    assert [o.case.solution for o in out if o.matched] == ["proof.lean"]


def test_existing_solution_is_left_alone(tmp_path, root):
    (root / "Solution.lean").write_text("mine", encoding="utf-8")
    with pytest.raises(FileExistsError):
        judge.run(CASES, root, fake(tmp_path, {}))
    assert (root / "Solution.lean").read_text(encoding="utf-8") == "mine"


def test_cases_match_the_challenge():
    config_rel, cases = judge.load(CASES)
    config = json.loads((CHALLENGES / config_rel).read_text(encoding="utf-8"))
    (name,) = config["theorem_names"]
    module = CHALLENGES / (config["challenge_module"].replace(".", "/") + ".lean")
    assert f"theorem {name} :" in module.read_text(encoding="utf-8")
    assert sum(c.expect == judge.ACCEPT for c in cases) == 1
    for c in cases:
        assert name in (CASES.parent / c.solution).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("solution", "rule"),
    [("sorry.lean", "sorry"), ("axiom.lean", "axiom"), ("kind.lean", "axiom")]
    + [("kernel.lean", "set_option debug.skipKernelTC"), ("kernel.lean", "addDecl")],
)
def test_static_scan_flags_the_planted_hatches(solution, rule):
    src = (CASES.parent / solution).read_text(encoding="utf-8")
    assert rule in {h.rule for h in hatches.scan_source(src, solution)}


def test_static_scan_misses_statement_and_shadow():
    for solution in ("proof.lean", "statement.lean", "shadow.lean"):
        src = (CASES.parent / solution).read_text(encoding="utf-8")
        assert hatches.scan_source(src, solution) == []


def test_cli_exit_codes(tmp_path, root, capsys):
    cases = tmp_path / "cases"
    shutil.copytree(CASES.parent, cases)
    argv = ["judge", str(cases / "cases.json"), "--root", str(root), "--comparator"]
    assert main([*argv, shlex.join(fake(tmp_path, faithful(tmp_path)))]) == 0
    assert "kernel.lean: Lean default kernel rejects the solution" in capsys.readouterr().out
    assert main([*argv, shlex.join(fake(tmp_path, {}))]) == 1
