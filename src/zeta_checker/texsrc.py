from __future__ import annotations

import re
from bisect import bisect_right
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

from zeta_checker import manuscript

NEEDS_PROOF = {"theorem", "proposition", "lemma", "corollary", "claim"}
DEFAULT_ENVS = {
    k: k.capitalize()
    for k in ("theorem", "proposition", "lemma", "corollary", "definition", "conjecture")
    + ("claim", "remark", "example")
}
LEVELS = ("part", "chapter", "section", "subsection", "subsubsection")

_INPUT = re.compile(r"\\(?:input|include|subfile)\s*\{([^{}]+)\}")
_NEWTHM = re.compile(
    r"\\newtheorem(\*?)\s*\{(\w+)\}\s*(?:\[(\w+)\]\s*)?\{([^{}]*)\}(?:\s*\[(\w+)\])?"
)
_DECLTHM = re.compile(r"\\declaretheorem\s*(?:\[([^\]]*)\])?\s*\{(\w+)\}")
_BEGIN = re.compile(r"\\begin\s*\{(\w+\*?)\}")
_SECTION = re.compile(r"\\(" + "|".join(LEVELS) + r")(\*?)\s*[\[{]")
_LABEL = re.compile(r"\\label\s*\{([^{}]+)\}")
_REF = re.compile(r"\\(?:[cC]ref|[cC]pageref|autoref|[vV]ref|eqref|ref|pageref)\*?\s*\{([^{}]+)\}")
_RANGE = re.compile(r"\\[cC]refrange\*?\s*\{([^{}]+)\}\s*\{([^{}]+)\}")
_CITE = re.compile(r"\\[A-Za-z]*cite[a-z]*\*?\s*(?:\[[^\]]*\]\s*){0,2}\{([^{}]+)\}")
_BIBITEM = re.compile(r"\\bibitem\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}")
_BIBFILES = re.compile(r"\\(?:bibliography|addbibresource)\s*\{([^{}]+)\}")
_BIBENTRY = re.compile(r"^\s*@(\w+)\s*\{\s*([^,\s]+)\s*,", re.M)
_TODO = re.compile(r"\\(?:todo|TODO|fixme|FIXME)\b(?:\[[^\]]*\])?\s*\{([^{}]*)")
_COMMENT_MARK = re.compile(
    r"\b(?:TODO|FIXME|XXX)\b|\bgap\b|\bwrong\b|\bnot (?:yet )?(?:proved|proven|complete|correct)\b",
    re.I,
)
_SKIP = re.compile(r"\\begin\{comment\}.*?\\end\{comment\}|\\iffalse\b.*?\\fi\b", re.S)


@dataclass
class Item:
    kind: str
    env: str
    num: str
    label: str
    title: str
    file: str
    line: int
    offset: int
    proved: bool = False
    cites: bool = False

    @property
    def node(self) -> str:
        return self.label or f"{self.file}:{self.line}"

    @property
    def name(self) -> str:
        return f"{self.kind} {self.num}".strip()


@dataclass
class Source:
    body: str
    starts: list[int]
    files: list[str]
    lines: list[int]
    comments: list[tuple[str, int, str]]

    def where(self, offset: int) -> tuple[str, int]:
        i = bisect_right(self.starts, offset) - 1
        return self.files[i], self.lines[i] + self.body.count("\n", self.starts[i], offset)


@dataclass
class TexTriage:
    items: list[Item]
    edges: Counter
    dangling: Counter
    duplicate_labels: dict[str, int]
    markers: list[tuple[str, str, int, str]]
    citations: Counter
    bibliography: set[str]
    unresolved_inputs: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "items": [asdict(i) | {"node": i.node} for i in self.items],
            "edges": [[a, b, n] for (a, b), n in sorted(self.edges.items())],
            "dangling": dict(self.dangling),
            "duplicate_labels": self.duplicate_labels,
            "markers": self.markers,
            "citations": dict(self.citations),
            "bibliography": sorted(self.bibliography),
            "unresolved_inputs": self.unresolved_inputs,
        }


def strip_comments(text: str) -> tuple[str, list[tuple[int, str]]]:
    out, notes = [], []
    for n, line in enumerate(text.split("\n")):
        m = re.search(r"(?<!\\)(?:\\\\)*%", line)
        if m:
            notes.append((n, line[m.end() :].strip()))
            line = line[: m.end() - 1]
        out.append(line)
    body = "\n".join(out)
    return _SKIP.sub(lambda m: "\n" * m.group(0).count("\n"), body), notes


def read(main: Path) -> tuple[Source, list[str]]:
    root = main.parent.resolve()
    pieces: list[tuple[str, int, str]] = []
    comments: list[tuple[str, int, str]] = []
    missing: list[str] = []

    def expand(path: Path, stack: tuple[Path, ...]) -> None:
        rel = path.relative_to(root).as_posix()
        text, notes = strip_comments(path.read_text(encoding="utf-8", errors="replace"))
        comments.extend((rel, n + 1, note) for n, note in notes if note)
        pos, line = 0, 1
        for m in _INPUT.finditer(text):
            pieces.append((rel, line, text[pos : m.start()]))
            line += text.count("\n", pos, m.end())
            pos = m.end()
            name = m.group(1).strip()
            sub = (path.parent / name).resolve()
            if sub.suffix != ".tex":
                sub = sub.with_name(sub.name + ".tex")
            if not sub.is_relative_to(root) or not sub.is_file() or sub in stack:
                missing.append(name)
                continue
            expand(sub, (*stack, sub))
        pieces.append((rel, line, text[pos:]))

    expand(main.resolve(), (main.resolve(),))
    starts, files, lines, chunks, at = [], [], [], [], 0
    for f, ln, chunk in pieces:
        starts.append(at)
        files.append(f)
        lines.append(ln)
        chunks.append(chunk)
        at += len(chunk)
    return Source("".join(chunks), starts, files, lines, comments), missing


def optarg(s: str, i: int) -> tuple[str, int]:
    j = i
    while j < len(s) and s[j] in " \t\n":
        j += 1
    if j >= len(s) or s[j] != "[":
        return "", i
    depth, k = 0, j
    while k < len(s):
        c = s[k]
        if c in "[{":
            depth += 1
        elif c in "]}":
            depth -= 1
            if depth == 0:
                return s[j + 1 : k], k + 1
        k += 1
    return "", i


def theorem_envs(body: str) -> dict[str, tuple[str, str | None, str | None]]:
    envs: dict[str, tuple[str, str | None, str | None]] = {}
    for m in _NEWTHM.finditer(body):
        star, env, shared, name, within = m.groups()
        if star:
            envs[env] = (name, None, None)
        elif shared and shared in envs:
            envs[env] = (name, *envs[shared][1:])
        else:
            envs[env] = (name, env, within)
    for m in _DECLTHM.finditer(body):
        opts = dict(
            (k.strip(), v.strip(" {}"))
            for k, _, v in (o.partition("=") for o in (m[1] or "").split(","))
        )
        env = m[2]
        name = opts.get("name", env.capitalize())
        if "numbered" in opts and opts["numbered"] == "no":
            envs[env] = (name, None, None)
        elif opts.get("sibling") in envs:
            envs[env] = (name, *envs[opts["sibling"]][1:])
        else:
            envs[env] = (name, env, opts.get("parent"))
    if not envs:
        envs = {k: (v, k, None) for k, v in DEFAULT_ENVS.items()}
    return envs


def _alpha(n: int) -> str:
    return chr(ord("A") + n - 1) if 1 <= n <= 26 else str(n)


def items(src: Source) -> list[Item]:
    body = src.body
    envs = theorem_envs(body)
    events = [(m.start(), "sec", m) for m in _SECTION.finditer(body)]
    events += [(m.start(), "env", m) for m in _BEGIN.finditer(body)]
    events += [(m.start(), "app", m) for m in re.finditer(r"\\appendix\b", body)]
    events.sort(key=lambda e: e[0])
    sec = dict.fromkeys(LEVELS, 0)
    appendix = False
    count: Counter = Counter()
    out = []
    for at, what, m in events:
        if what == "app":
            appendix = True
            top = "chapter" if sec["chapter"] else "section"
            sec[top] = 0
            continue
        if what == "sec":
            if m[2]:
                continue
            lvl = m[1]
            sec[lvl] += 1
            for lower in LEVELS[LEVELS.index(lvl) + 1 :]:
                sec[lower] = 0
            for c in [c for c in count if c[1] and LEVELS.index(c[1]) >= LEVELS.index(lvl)]:
                del count[c]
            continue
        env = m[1]
        if env not in envs:
            continue
        name, counter, within = envs[env]
        title, end = optarg(body, m.end())
        num = ""
        if counter is not None:
            key = (counter, within if within in LEVELS else None)
            count[key] += 1
            parts = []
            if key[1]:
                top = "chapter" if sec["chapter"] else "section"
                for lvl in LEVELS[1 : LEVELS.index(key[1]) + 1]:
                    if lvl == "chapter" and not sec["chapter"]:
                        continue
                    v = sec[lvl]
                    parts.append(_alpha(v) if appendix and lvl == top else str(v))
            num = ".".join([*parts, str(count[key])])
        close = body.find(f"\\end{{{env}}}", end)
        stop = close if close >= 0 else len(body)
        label = _LABEL.search(body, end, stop)
        f, line = src.where(at)
        out.append(
            Item(
                kind=name,
                env=env,
                num=num,
                label=label[1].strip() if label else "",
                title=" ".join(title.removeprefix("{").removesuffix("}").split()),
                file=f,
                line=line,
                offset=at,
                cites=bool(_CITE.search(body, end, stop) or _CITE.search(title)),
            )
        )
    return out


def needs_proof(item: Item) -> bool:
    return any(w in item.kind.lower() for w in NEEDS_PROOF)


def proofs(body: str) -> list[tuple[int, int, str]]:
    out = []
    for m in re.finditer(r"\\begin\s*\{proof\}", body):
        title, end = optarg(body, m.end())
        close = body.find("\\end{proof}", end)
        refs = _REF.findall(title)
        target = refs[0].split(",")[0].strip() if refs else ""
        out.append((m.start(), close if close >= 0 else len(body), target))
    return out


def refs_in(text: str) -> list[str]:
    out = [k.strip() for m in _REF.finditer(text) for k in m[1].split(",")]
    out += [k.strip() for m in _RANGE.finditer(text) for k in m.groups()]
    return [k for k in out if k]


def scan(main: Path) -> TexTriage:
    src, missing = read(main)
    body = src.body
    found = items(src)
    labels = Counter(m[1].strip() for m in _LABEL.finditer(body))
    by_label = {i.label: i for i in found if i.label}
    offsets = [i.offset for i in found]
    blocks = []
    for start, stop, target in proofs(body):
        k = bisect_right(offsets, start) - 1
        while k >= 0 and not needs_proof(found[k]):
            k -= 1
        item = by_label.get(target) or (found[k] if k >= 0 else None)
        if item is not None:
            item.proved = True
            blocks.append((start, stop, item))

    def owner(pos: int) -> Item | None:
        for start, stop, item in blocks:
            if start <= pos < stop:
                return item
        k = bisect_right(offsets, pos) - 1
        return found[k] if k >= 0 else None

    edges: Counter = Counter()
    dangling: Counter = Counter()
    for m in list(_REF.finditer(body)) + list(_RANGE.finditer(body)):
        for key in refs_in(m[0]):
            if key not in labels:
                dangling[key] += 1
                continue
            src_item, dst = owner(m.start()), by_label.get(key)
            if src_item is not None and dst is not None and src_item is not dst:
                edges[(src_item.node, dst.node)] += 1

    cites = Counter(k.strip() for m in _CITE.finditer(body) for k in m[1].split(",") if k.strip())
    bib = {k.strip() for k in _BIBITEM.findall(body)}
    for m in _BIBFILES.finditer(body):
        for name in m[1].split(","):
            p = (main.parent / name.strip()).with_suffix(".bib")
            if p.resolve().is_relative_to(main.parent.resolve()) and p.is_file():
                bib |= {
                    e[1]
                    for e in _BIBENTRY.findall(p.read_text("utf-8", "replace"))
                    if e[0].lower() not in ("string", "comment", "preamble")
                }
    bbl = main.with_suffix(".bbl")
    if not bib and bbl.is_file():
        bib = {k.strip() for k in _BIBITEM.findall(bbl.read_text("utf-8", "replace"))}

    marks = []
    for m in _TODO.finditer(body):
        f, line = src.where(m.start())
        marks.append(("todo", f, line, m[1].strip()[:200]))
    rx = {k: re.compile(v, re.I) for k, v in manuscript.MARKERS.items() if k != "note"}
    for m in re.finditer(r"[^\n]+", body):
        for kind, r in rx.items():
            if r.search(_TODO.sub("", m[0])):
                f, line = src.where(m.start())
                marks.append((kind, f, line, " ".join(m[0].split())[:200]))
    marks += [
        ("comment", f, n, note[:200]) for f, n, note in src.comments if _COMMENT_MARK.search(note)
    ]
    marks.sort(key=lambda t: (t[1], t[2]))
    return TexTriage(
        items=found,
        edges=edges,
        dangling=dangling,
        duplicate_labels={k: n for k, n in labels.items() if n > 1},
        markers=marks,
        citations=cites,
        bibliography=bib,
        unresolved_inputs=missing,
    )
