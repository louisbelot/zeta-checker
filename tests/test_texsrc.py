from pathlib import Path

import pytest

from zeta_checker import resgraph, texsrc

PAPER = Path(__file__).parent / "fixtures" / "tex" / "paper" / "main.tex"


@pytest.fixture(scope="module")
def tr():
    return texsrc.scan(PAPER)


def by(tr, node):
    (item,) = [i for i in tr.items if i.node == node]
    return item


def test_numbering_follows_latex(tr):
    names = [i.name for i in tr.items]
    assert names == [
        "Theorem 1.1",
        "Definition 1.2",
        "Claim",
        "Lemma 2.1",
        "Lemma 2.2",
        "Remark 1",
        "Lemma 2.3",
        "Lemma 2.4",
        "Lemma 2.5",
        "Proposition A.1",
    ]
    assert by(tr, "thm:main").title == "Main theorem"
    assert by(tr, "lem:weil").title == "Weil \\cite{weil}"


def test_inputs_are_spliced_with_their_own_lines(tr):
    assert (by(tr, "def:z").file, by(tr, "def:z").line) == ("sections/defs.tex", 1)
    assert (by(tr, "lem:a").file, by(tr, "lem:a").line) == ("main.tex", 18)
    assert by(tr, "prop:late").line == 53


def test_outside_inputs_and_dead_code_are_not_read(tr):
    assert tr.unresolved_inputs == ["../outside"]
    nodes = {i.node for i in tr.items}
    assert "thm:outside" not in nodes and "thm:hidden" not in nodes


def test_edges_follow_proofs_and_targets(tr):
    assert dict(tr.edges) == {
        ("thm:main", "lem:a"): 2,
        ("thm:main", "prop:late"): 2,
        ("sections/defs.tex:4", "thm:main"): 1,
        ("lem:a", "lem:b"): 1,
        ("lem:b", "lem:a"): 1,
    }
    assert dict(tr.dangling) == {"lem:missing": 1}
    assert tr.duplicate_labels == {"lem:a": 2}


def test_proofs(tr):
    unproved = [i.node for i in tr.items if texsrc.needs_proof(i) and not i.proved]
    assert unproved == ["sections/defs.tex:4", "lem:weil", "lem:open"]
    assert by(tr, "lem:weil").cites
    assert not by(tr, "lem:open").cites
    assert by(tr, "lem:b").proved and not by(tr, "main.tex:27").proved


def test_graph_facts(tr):
    nodes = [i.node for i in tr.items]
    assert resgraph.cycles(nodes, tr.edges) == [["lem:a", "lem:b"]]
    assert resgraph.forward(nodes, tr.edges) == [
        ("thm:main", "lem:a"),
        ("thm:main", "prop:late"),
        ("lem:a", "lem:b"),
    ]
    assert resgraph.cone("thm:main", tr.edges) == {"thm:main", "lem:a", "lem:b", "prop:late"}
    assert resgraph.depth("thm:main", nodes, tr.edges) == 1


def test_markers_and_citations(tr):
    assert [(k, f, n) for k, f, n, _ in tr.markers] == [
        ("comment", "main.tex", 22),
        ("todo", "main.tex", 37),
        ("omitted", "main.tex", 57),
    ]
    assert tr.markers[1][3] == "write the proof"
    assert dict(tr.citations) == {"weil": 1, "conrey": 1, "nobody": 1}
    assert tr.bibliography == {"weil", "conrey", "uncited"}


@pytest.mark.parametrize(
    ("line", "kept", "note"),
    [
        ("50\\% done % real note", "50\\% done ", "real note"),
        ("a\\\\% gone", "a\\\\", "gone"),
        ("no comment", "no comment", None),
    ],
)
def test_comment_stripping(line, kept, note):
    body, notes = texsrc.strip_comments(line)
    assert body == kept
    assert notes == ([] if note is None else [(0, note)])


def test_iffalse_keeps_line_count():
    body, _ = texsrc.strip_comments("a\n\\iffalse\nb\nc\n\\fi\nd")
    assert body.split("\n") == ["a", "", "", "", "", "d"]


def test_declaretheorem_and_defaults():
    envs = texsrc.theorem_envs(
        "\\declaretheorem[name=Theorem, parent=section]{thm}"
        "\\declaretheorem[sibling=thm]{lem}\\declaretheorem[numbered=no]{fact}"
    )
    assert envs == {
        "thm": ("Theorem", "thm", "section"),
        "lem": ("Lem", "thm", "section"),
        "fact": ("Fact", None, None),
    }
    assert texsrc.theorem_envs("")["lemma"] == ("Lemma", "lemma", None)


def test_input_cycle_stops(tmp_path):
    (tmp_path / "a.tex").write_text("\\begin{theorem}x\\end{theorem}\\input{b}", encoding="utf-8")
    (tmp_path / "b.tex").write_text("\\begin{lemma}y\\end{lemma}\\input{a}", encoding="utf-8")
    tr = texsrc.scan(tmp_path / "a.tex")
    assert [i.name for i in tr.items] == ["Theorem 1", "Lemma 1"]
    assert tr.unresolved_inputs == ["a"]


def test_chapters_and_appendix_letters(tmp_path):
    src = (
        "\\newtheorem{theorem}{Theorem}[chapter]\\newtheorem{lemma}[theorem]{Lemma}"
        "\\chapter{One}\\begin{theorem}\\end{theorem}\\section{S}\\begin{lemma}\\end{lemma}"
        "\\chapter{Two}\\begin{lemma}\\end{lemma}\\appendix\\chapter{X}\\begin{theorem}\\end{theorem}"
    )
    (tmp_path / "book.tex").write_text(src, encoding="utf-8")
    tr = texsrc.scan(tmp_path / "book.tex")
    assert [i.name for i in tr.items] == ["Theorem 1.1", "Lemma 1.2", "Lemma 2.1", "Theorem A.1"]
