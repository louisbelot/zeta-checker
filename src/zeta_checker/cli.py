from __future__ import annotations

import argparse
import json
import math
import os
import shlex
import sys
import time
from collections import Counter
from dataclasses import asdict
from itertools import combinations, permutations
from pathlib import Path

import mpmath
import numpy as np

from zeta_checker import (
    archive,
    argument,
    audit,
    bias,
    bounds,
    chars,
    classno,
    colossal,
    criteria,
    debruijn,
    declgraph,
    dh,
    enclose,
    explicit,
    fetch,
    forms,
    grh,
    hatches,
    imports,
    inequity,
    judge,
    lake,
    lehmer,
    lfunc,
    li,
    lowzeros,
    manuscript,
    multirace,
    nicolas,
    pages,
    pdftext,
    race,
    realzeros,
    resgraph,
    riesz,
    sharp,
    statements,
    texsrc,
    turing,
    zeros,
)
from zeta_checker.reference import REFERENCES

RS_PUBLISHED = {3: "0.9990", 4: "0.9959"}


def table(rows: list, headers: list[str]) -> str:
    numeric = [bool(rows) and all(isinstance(r[i], int) for r in rows) for i in range(len(headers))]
    rows = [[str(c) for c in r] for r in rows]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    fmt = "  ".join(
        f"{{:{'>' if num else '<'}{w}}}" for num, w in zip(numeric, widths, strict=True)
    )
    lines = [fmt.format(*headers)] + [fmt.format(*r) for r in rows]
    return "\n".join(line.rstrip() for line in lines)


def dump(path: Path | None, body) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {path}")


def cmd_fetch(args) -> int:
    sources = fetch.load(args.manifest)
    root = args.workspace / "downloads"
    if args.upstream:
        rows = fetch.upstream(sources) + fetch.next_parts(sources)
    elif args.rehash:
        rows = fetch.rehash(sources)
    else:
        rows = fetch.sync(sources, root, record=args.record)
        if args.record:
            fetch.save(args.manifest, sources)
    print(
        table(
            [(r.name, r.state, r.size, r.sha256[:16], r.detail) for r in rows],
            ["file", "state", "bytes", "sha256", ""],
        )
    )
    files = [r for r in rows if r.state != "absent"]
    print(f"{sum(r.size for r in files)} bytes in {len(files)} files")
    bad = [r for r in rows if r.state in ("changed", "new")]
    return 1 if bad else 0


def cmd_extract(args) -> int:
    paths = archive.parts(args.workspace / "downloads", args.stem)
    with archive.stream(paths) as f:
        size, digest = fetch.digest(f)
    known = fetch.joined(args.manifest).get(args.stem)
    if known is None:
        state = "recorded" if args.record else "not in the manifest"
        if args.record:
            fetch.record_joined(args.manifest, args.stem, len(paths), size, digest)
    elif known == {"parts": len(paths), "size": size, "sha256": digest}:
        state = "matches the manifest"
    else:
        state = f"differs from the manifest: {known}"
    print(f"joined {args.stem}: {size} bytes, sha256 {digest} ({state})")
    if state.startswith("differs"):
        return 1
    with archive.stream(paths) as f:
        packed, unpacked, members = archive.gzip_check(f)
    print(
        f"{len(paths)} parts, {packed} bytes compressed, {unpacked} bytes of tar, "
        f"{members} gzip member{'s' * (members != 1)}"
    )
    if args.list:
        with archive.stream(paths) as f:
            found = archive.listing(f)
    else:
        found = archive.extract(paths, args.workspace / args.into)
        print(f"extracted into {args.workspace / args.into}")
    print(
        f"{found.members} members: {found.files} files, {found.dirs} directories, "
        f"{found.bytes} bytes"
    )
    for label, items in (
        ("unsafe", found.unsafe),
        ("unportable", found.unportable),
        ("colliding", found.collisions),
    ):
        print(f"{label}: {len(items)}")
        for item in items[:20]:
            print(f"  {item}")
    print(table(sorted(found.top.items(), key=lambda kv: -kv[1]), ["top level", "files"]))
    return 0 if found.clean else 1


def cmd_inventory(args) -> int:
    if args.archive is None:
        inv = archive.inventory(args.root, depth=args.depth)
    else:
        paths = archive.parts(args.archive.parent, args.archive.name)
        inv = archive.inventory_pairs(archive.read_members(paths, args.under), args.depth)
    print(f"{inv.files} files, {inv.lines} lines, {inv.bytes} bytes under {args.root}")
    by = lambda t: sorted(t.items(), key=lambda kv: -kv[1][1])  # noqa: E731
    print(table([(k, *v) for k, v in by(inv.by_ext)], ["extension", "files", "lines", "bytes"]))
    print()
    print(table([(k, *v) for k, v in by(inv.by_dir)], ["directory", "files", "lines", "bytes"]))
    print()
    print(table(inv.largest, ["lines", "largest files"]))
    dump(args.json, asdict(inv))
    return 0


def cmd_pdftext(args) -> int:
    out = args.out or args.workspace / "text"
    for pdf in args.pdf:
        doc = pdftext.read(pdf, args.engine)
        written = pdftext.write(doc, out, pdf.stem)
        dump(out / f"{pdf.stem}.meta.json", doc.meta | {"engine": doc.engine})
        chars = sum(len(p) for p in doc.pages)
        print(
            f"{pdf.name}: {len(doc.pages)} pages, {chars} characters, "
            f"{len(doc.outline)} outline entries ({doc.engine})"
        )
        for path in written:
            print(f"  {path}")
    return 0


def cmd_find(args) -> int:
    hits = pdftext.find(args.text.read_text(encoding="utf-8"), args.pattern)
    for page, line, text in hits[: args.limit]:
        print(f"p{page}:{line}: {text}")
    print(f"{len(hits)} matching lines")
    return 0


def print_graph(nodes: list[str], edges, names: dict[str, str], main: str | None) -> dict:
    loops = resgraph.cycles(nodes, edges)
    ahead = resgraph.forward(nodes, edges)
    print(f"\ncycles among results: {len(loops)}")
    for c in loops:
        print("  " + " -> ".join(names[v] for v in c))
    print(f"references to a result stated later: {len(ahead)}")
    for a, b in ahead[:20]:
        print(f"  {names[a]} -> {names[b]}")
    out = {"cycles": loops, "forward": ahead}
    if main is not None:
        reach = resgraph.cone(main, edges)
        d = resgraph.depth(main, nodes, edges)
        print(f"cone of {names[main]}: {len(reach)} of {len(nodes)} results, longest chain {d}")
        out |= {"main": main, "cone": sorted(reach, key=nodes.index), "depth": d}
    return out


def cmd_manuscript(args) -> int:
    outline = args.text.with_name(args.text.name.removesuffix(".txt") + ".outline.txt")
    tr = manuscript.triage(
        args.text.read_text(encoding="utf-8"),
        outline.read_text(encoding="utf-8") if outline.exists() else "",
    )
    if args.main is not None and args.main not in {r.num for r in tr.results}:
        raise SystemExit(f"no numbered result {args.main}")
    if tr.chapters:
        print(table([(t, p, n) for t, p, n in tr.chapters], ["part", "page", "pages"]))
        print()
    kinds = Counter(r.kind for r in tr.results)
    print(f"numbered results: {len(tr.results)}")
    print(table(kinds.most_common(), ["kind", "count"]))
    if args.index:
        for r in tr.results:
            title = f" ({r.title})" if r.title else ""
            print(f"  p{r.page}  {r.label}{title}")
    labels = {r.num: r for r in tr.results}
    refs = sum(tr.edges.values())
    print(f"\ncross-references between numbered results: {refs} ({len(tr.edges)} distinct pairs)")
    rows = [
        (labels[n].label, labels[n].page, k, labels[n].title[:60])
        for n, k in tr.indegree().most_common(args.top)
    ]
    print(table(rows, ["most referenced", "page", "from", "title"]))
    internal = {k: v for k, v in tr.dangling.items() if k.split()[1].count(".") >= 2}
    print(f"\nreferences to numbers with no header: {sum(tr.dangling.values())}")
    print(f"  of those, numbered with at least three parts: {len(internal)}")
    for k, v in sorted(internal.items()):
        print(f"    {k}  x{v}")
    print(f"numbers used by two headers: {len(tr.duplicates)}")
    for num, rs in tr.duplicates.items():
        print(f"  {num}: " + ", ".join(f"{r.kind} p{r.page}" for r in rs))
    missing = [(n, why) for v in tr.gaps.values() for n, why in v]
    print(f"gaps in the numbering: {len(missing)}")
    for n, why in missing:
        print(f"  {n}  {why or 'not found anywhere'}")
    print(f"\nmarkers: {len(tr.markers)}")
    for kind, page, line, text in tr.markers:
        print(f"  p{page}:{line} [{kind}] {text[:140]}")
    cited = sorted(tr.citations.items(), key=lambda kv: -len(kv[1]))
    total = sum(len(v) for v in tr.citations.values())
    print(f"\nbibliography: {len(tr.bibliography)} entries, {len(cited)} cited, {total} citations")
    rows = [(k, len(v), len(set(v)), tr.bibliography[k][:70]) for k, v in cited[: args.top]]
    print(table(rows, ["key", "cites", "pages", "entry"]))
    never = sorted(set(tr.bibliography) - set(tr.citations))
    print(f"entries never cited in brackets: {len(never)}")
    nodes = list(dict.fromkeys(r.num for r in tr.results))
    names = {n: labels[n].label for n in nodes}
    graph = print_graph(nodes, tr.edges, names, args.main)
    dump(args.json, tr.as_dict() | {"graph": graph})
    return 0


def cmd_tex(args) -> int:
    tr = texsrc.scan(args.main_tex)
    if args.main is not None and args.main not in {i.label for i in tr.items}:
        raise SystemExit(f"no result labelled {args.main}")
    kinds = Counter(i.kind for i in tr.items)
    print(f"theorem-like environments: {len(tr.items)}")
    print(table(kinds.most_common(), ["kind", "count"]))
    if args.index:
        for i in tr.items:
            title = f" ({i.title})" if i.title else ""
            print(f"  {i.file}:{i.line}  {i.name}{title}  [{i.node}]")
    if tr.unresolved_inputs:
        print(f"inputs not read: {', '.join(tr.unresolved_inputs)}")
    names = {i.node: i.name or i.node for i in tr.items}
    refs = sum(tr.edges.values())
    print(f"\nreferences between results: {refs} ({len(tr.edges)} distinct pairs)")
    print(f"references to undefined labels: {sum(tr.dangling.values())}")
    for k, v in sorted(tr.dangling.items()):
        print(f"  {k}  x{v}")
    print(f"labels defined twice: {len(tr.duplicate_labels)}")
    for k, v in sorted(tr.duplicate_labels.items()):
        print(f"  {k}  x{v}")
    unproved = [i for i in tr.items if texsrc.needs_proof(i) and not i.proved]
    print(f"\nresults with no proof environment: {len(unproved)}")
    rows = [(f"{i.file}:{i.line}", i.name, "yes" if i.cites else "", i.node) for i in unproved]
    print(table(rows, ["where", "result", "cites", "label"]))
    print(f"\nmarkers: {len(tr.markers)}")
    for kind, f, n, text in tr.markers:
        print(f"  {f}:{n} [{kind}] {text[:140]}")
    unknown = sorted(set(tr.citations) - tr.bibliography) if tr.bibliography else []
    print(f"\nbibliography: {len(tr.bibliography)} entries, {len(tr.citations)} keys cited")
    print(f"  cited but not in the bibliography: {', '.join(unknown) or '-'}")
    print(f"  never cited: {len(tr.bibliography - set(tr.citations))}")
    graph = print_graph([i.node for i in tr.items], tr.edges, names, args.main)
    dump(args.json, tr.as_dict() | {"graph": graph})
    return 0


def cmd_config(args) -> int:
    lk = lake.load(args.root)
    print(f"toolchain: {lk.toolchain}")
    print(f"lakefile: {lk.lakefile}")
    for note in lk.notes:
        print(f"note: {note}")
    print()
    print(
        table(
            [(p["name"], p["lakefile"], p["manifest"], p["match"]) for p in lake.pins(lk)],
            ["require", "lakefile rev", "manifest rev", "same"],
        )
    )
    print()
    pk = lake.packages(lk)
    print(
        table(
            [(p["name"], p["rev"], p["inputRev"], p["inherited"], p["url"]) for p in pk],
            ["package", "rev", "inputRev", "inherited", "url"],
        )
    )
    print()
    print("arguments and options:")
    for row in lake.arguments(lk):
        print(f"  {row}")
    found = lake.native(lk)
    print(f"native code keys: {found or 'none'}")
    cov = lake.coverage(lk)
    print()
    print(f"modules under srcDir: {cov['modules']}")
    print(table(sorted(cov["per_lib"].items()), ["lean_lib", "modules"]))
    print(f"libs outside defaultTargets: {cov['not_default'] or 'none'}")
    print(f"modules matched by no lib: {len(cov['unmatched'])}")
    for mod in cov["unmatched"][:20]:
        print(f"  {mod}")
    print(f"modules matched by more than one lib: {cov['multiple']}")
    stray = lake.stray_files(args.root)
    print(f"files other than .lean and Lake config: {len(stray)}")
    for rel, kind in stray[:20]:
        print(f"  {kind:>14}  {rel}")
    dump(
        args.json,
        {
            "toolchain": lk.toolchain,
            "lakefile": lk.lakefile,
            "notes": lk.notes,
            "pins": lake.pins(lk),
            "packages": pk,
            "arguments": lake.arguments(lk),
            "native": found,
            "coverage": cov,
            "stray": stray,
        },
    )
    return 0


def sources(args):
    if args.archive is None:
        return hatches.read(args.root)
    paths = archive.parts(args.archive.parent, args.archive.name)
    pairs = archive.read_members(paths, args.under, ".lean")
    return ((rel, data) for rel, data in pairs if not hatches.SKIP_DIRS & set(rel.split("/")[:-1]))


def cmd_scan(args) -> int:
    label = (args.archive or args.root).as_posix()
    report = hatches.scan_pairs(label, sources(args))
    print(f"{report.files} files, {report.lines} lines, {report.bytes} bytes scanned")
    if report.bad_utf8:
        print(f"not valid UTF-8: {len(report.bad_utf8)}")
    rows = report.counts()
    print(table(rows, ["risk", "group", "rule", "hits", "files"]) if rows else "no hits")
    keep = hatches.RISKS[: hatches.RISKS.index(args.risk) + 1]
    for risk, _, rule, _, _ in rows:
        if risk not in keep:
            continue
        sample = [h for h in report.hits if h.rule == rule and h.risk == risk][: args.show]
        print(f"\n[{risk}] {rule}")
        for h in sample:
            print(f"  {h.file}:{h.line}  {h.text}")
    dump(args.json, report.as_dict())
    return 0


def cmd_statements(args) -> int:
    lk = lake.load(args.root)
    src = args.root / lk.config.get("srcDir", ".")
    parsed, thms, wanted = audit.theorems(args.root, lk, args.module or lake.roots(lk))
    body = {"modules": [], "theorems": []}
    for m in parsed:
        print(f"{m.file}")
        print(f"  imports: {', '.join(m.imports) or 'none'}")
        print(f"  open: {'; '.join(m.opens) or 'none'}")
        own = [i for i in m.imports if (src / Path(*i.split("."))).with_suffix(".lean").exists()]
        print(f"  project imports: {', '.join(own) or 'none'}")
        ctx = statements.context((args.root / m.file).read_text(encoding="utf-8"))
        print(f"  instance, attribute, option, notation or open commands: {len(ctx)}")
        for line, _, text in ctx:
            print(f"    {m.file}:{line}  {text[:120]}")
        for d in m.decls:
            proof = f" := {d.body[:160]}" if d.body else ""
            print(f"  {d.file}:{d.line}  {d.signature}{proof}")
        mod = asdict(m)
        for d in mod["decls"]:
            del d["raw"]
        body["modules"].append(mod)
    print()
    for t in thms:
        print(f"{t.decl}  ({t.file}:{t.line})")
        if t.unfolds:
            print(f"  statement unfolds {t.unfolds}")
        for kind, text in t.shape:
            print(f"  {kind:<10} {text}")
        print(f"  names: {', '.join(t.names)}")
        ref = REFERENCES.get(t.reference)
        if t.exact:
            print(f"  this is {ref.name} itself: {ref.repo}@{ref.rev[:12]} {ref.path}:{ref.line}")
        elif ref is not None:
            print(f"  against {ref.name} ({ref.repo}@{ref.rev[:12]} {ref.path}:{ref.line})")
            for kind, ours, theirs, verdict in t.rows:
                print(f"    {kind:<10} {verdict}")
                if verdict != "same":
                    print(f"      here:    {ours}")
                    print(f"      mathlib: {theirs}")
        body["theorems"].append(asdict(t))
        print()
    if args.trace:
        declared, overrides, n = statements.trace(sources(args), wanted)
        print(f"names traced through {n} files: {', '.join(sorted(wanted))}")
        print(f"declarations with one of these names: {len(declared)}")
        for rel, line, kind, name in declared:
            print(f"  {rel}:{line}  {kind} {name}")
        print(f"notation, syntax or macros mentioning them: {len(overrides)}")
        for rel, line, kind, text in overrides:
            print(f"  {rel}:{line}  {kind} {text}")
        body["trace"] = {"names": sorted(wanted), "declared": declared, "overrides": overrides}
    dump(args.json, body)
    return 0


def cmd_audit(args) -> int:
    report = audit.run(args.root, lambda: sources(args), args.module)
    print(f"{report['root']}: {report['toolchain']}, {report['lakefile']}")
    src, cone = report["sources"], report["cone"]
    print(f"{src['modules']} modules, {src['lines']} lines; cone of {', '.join(report['modules'])}")
    print(f"  {cone['modules']} modules, {cone['lines']} lines")
    print(table([(s, n) for s, n in report["severity"].items()], ["severity", "findings"]))
    keep = audit.SEVERITIES[: audit.SEVERITIES.index(args.severity) + 1]
    for f in report["findings"]:
        if f["severity"] in keep:
            at = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"[{f['severity']}] {f['code']}  {at}  {f['detail'][:160]}")
    if report["low_in_cone"]:
        print("low-risk hits inside the cone, counted only:")
        print(table(sorted(report["low_in_cone"].items(), key=lambda kv: -kv[1]), ["rule", "hits"]))
    dump(args.json, report)
    worst = audit.worst(report)
    return 2 if worst == "critical" else 1 if worst == "high" else 0


def cmd_decls(args) -> int:
    lk = lake.load(args.root)
    src_dir = lk.config.get("srcDir", ".")
    roots = set(args.roots or lake.roots(lk))
    g = declgraph.build(lambda: sources(args))
    edges = len(g.targets)
    kinds = Counter(g.kinds)
    anonymous = sum(1 for n in g.names if "<instance " in n)
    print(f"{len(g)} declarations in {len(g.paths)} files, {edges} name references resolved")
    print(table(kinds.most_common(), ["kind", "count"]))
    print(f"anonymous instances (reachable only through instance search): {anonymous}")
    print(f"full names declared more than once: {g.repeated}")
    if args.start:
        missing = [n for n in args.start if n not in g.index]
        if missing:
            print(f"not declared: {', '.join(missing)}", file=sys.stderr)
            return 2
        start = [g.index[n] for n in args.start]
        roots = set(args.start)
    else:
        start = [
            v for v in range(len(g)) if imports.module_of(g.paths[g.files[v]], src_dir) in roots
        ]
    t = declgraph.dominator_tree(g, start)
    reached = list(t.idom)
    total_lines = sum(g.sizes)
    hit_lines = sum(g.sizes[v] for v in reached)
    print(f"\nroots: {len(start)} declarations in {', '.join(sorted(roots))}")
    print(
        f"reached by name from the roots: {len(reached)} declarations "
        f"({100 * len(reached) / max(len(g), 1):.1f}%), {hit_lines} of {total_lines} lines"
    )
    every = declgraph.folders(g, range(len(g)), args.folder_depth)
    hit = declgraph.folders(g, reached, args.folder_depth)
    rows = [(k, n, hit[k], f"{100 * hit[k] / n:.0f}%") for k, n in every.most_common(args.top) if n]
    print(table(rows, ["folder", "lines", "reached", "share"]))
    floor = max(1, round(args.min_share * hit_lines))
    tree = declgraph.spine(t, floor, args.depth)
    print(f"\ndominator tree, subtrees of at least {floor} lines, depth {args.depth}:")
    out_rows = []
    for depth, v in tree:
        print(f"{'  ' * depth}{g.names[v]}  [{t.count[v]} decls, {t.lines[v]} lines]  {g.where(v)}")
        out_rows.append((depth, g.names[v], t.lines[v], f"({t.count[v]:,} decls)"))
    if args.web:
        dump(args.web, declgraph.web(g, t, args.web_min_lines) | {"roots": sorted(roots)})
    if args.svg:
        args.svg.parent.mkdir(parents=True, exist_ok=True)
        title = f"Dominator tree from {', '.join(sorted(roots))} ({len(reached):,} declarations)"
        args.svg.write_text(declgraph.svg(out_rows, title), encoding="utf-8")
        print(f"wrote {args.svg}")
    dump(
        args.json,
        {
            "declarations": len(g),
            "kinds": dict(kinds),
            "references": edges,
            "anonymous_instances": anonymous,
            "repeated_names": g.repeated,
            "roots": [g.names[v] for v in start],
            "reached": len(reached),
            "reached_lines": hit_lines,
            "lines": total_lines,
            "folders": {k: [n, hit[k]] for k, n in every.items()},
            "tree": [
                {
                    "depth": depth,
                    "name": g.names[v],
                    "at": g.where(v),
                    "decls": t.count[v],
                    "lines": t.lines[v],
                }
                for depth, v in tree
            ],
        },
    )
    return 0


def cmd_imports(args) -> int:
    lk = lake.load(args.root)
    src_dir = lk.config.get("srcDir", ".")
    g = imports.build_pairs(sources(args), src_dir)
    roots = args.roots or lake.roots(lk)
    cone = g.cone(roots)
    packages = imports.package_roots(lk.manifest)
    n, lines, size = g.totals(g.imports)
    c_n, c_lines, c_size = g.totals(cone)
    print(f"{n} modules, {lines} lines, {size} bytes under {src_dir}")
    print(f"import cone of {', '.join(roots)}: {c_n} modules, {c_lines} lines, {c_size} bytes")
    print(f"outside the cone: {n - c_n} modules, {lines - c_lines} lines")
    edges = sum(len(v) for v in g.imports.values())
    print(f"import edges: {edges}")
    print(table(g.external().most_common(), ["external root", "imports"]))
    shadow = g.shadowing(packages)
    print(f"project modules named like a dependency or Lean core: {len(shadow)}")
    for mod in shadow[:20]:
        print(f"  {mod}")
    bad = g.unresolved(packages)
    print(f"imports matching no project module and no dependency: {len(bad)}")
    for mod, dep in bad[:20]:
        print(f"  {mod} imports {dep}")
    print(f"files starting with a license or copyright header: {len(g.headers)}")
    body = {
        "roots": roots,
        "cone": sorted(cone),
        "external": dict(g.external()),
        "shadowing": shadow,
        "unresolved": bad,
        "headers": g.headers,
    }
    if args.hatches:
        hits = json.loads(args.hatches.read_text(encoding="utf-8"))["hits"]
        rows = {}
        for h in hits:
            key = (h["risk"], h["rule"])
            inside = imports.module_of(h["file"], src_dir) in cone
            row = rows.setdefault(key, [0, 0, set(), set()])
            row[0] += 1
            row[1] += inside
            row[2].add(h["file"])
            if inside:
                row[3].add(h["file"])
        order = {r: i for i, r in enumerate(hatches.RISKS)}
        ranked = sorted(rows.items(), key=lambda kv: (order[kv[0][0]], -kv[1][0]))
        print()
        print(
            table(
                [(r, rule, v[0], v[1], len(v[2]), len(v[3])) for (r, rule), v in ranked],
                ["risk", "rule", "hits", "in cone", "files", "in cone"],
            )
        )
        body["hatches"] = {f"{r} {rule}": v[:2] for (r, rule), v in ranked}
    dump(args.json, body)
    return 0


def cmd_forms(args) -> int:
    if not args.audit:
        rows = [(f.name, f.relation, f.source, f.file) for f in forms.FORMS]
        print(table(rows, ["form", "relation", "source", "file"]))
        return 0
    text = forms.report(json.loads(args.audit.read_text(encoding="utf-8")))
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        sys.stdout.write(text)
    return 0


def cmd_criteria(args) -> int:
    exc = criteria.robin_exceptions(args.robin)
    largest = f", largest {exc[-1]}" if exc else ""
    print(f"Robin, n <= {args.robin}: {len(exc)} exceptions{largest}")
    print("  " + " ".join(map(str, exc)))
    lag = criteria.lagarias(args.robin)
    print(
        f"Lagarias, n <= {args.robin}: {len(lag.violations)} violations, equality at "
        f"{lag.equal}, tightest n = {lag.tightest} (relative slack {lag.slack:.4g})"
    )
    lam = li.li_coefficients(args.li, r=args.radius, m=args.points)
    rows = [(n, f"{x:.12f}") for n, x in enumerate(lam, 1)]
    print(f"\nLi coefficients (contour r = {args.radius}, {args.points} points)")
    print(table(rows, ["n", "lambda_n"]))
    if args.baez_duarte:
        N = args.baez_duarte
        G = criteria.gram_matrix(N)
        d = criteria.baez_duarte_float(N, G)
        v = criteria.baez_duarte_bcf(N, G)
        shown = sorted({*range(2, min(N, 10) + 1), *range(max(N // 10, 2), N + 1, max(N // 10, 1))})
        rows = [
            (
                n,
                f"{d[n - 1]:.9f}",
                f"{d[n - 1] * math.log(n):.6f}",
                f"{v[n - 2]:.9f}",
                f"{v[n - 2] * math.log(n):.6f}",
            )
            for n in shown
        ]
        print(f"\nBaez-Duarte distance (Landreau-Richard constant {criteria.LANDREAU_RICHARD:.6f})")
        print("least squares, and Bettin-Conrey-Farmer c_k = -mu(k)(1 - log k / log N)")
        print(table(rows, ["N", "d_N^2", "d_N^2 log N", "BCF d_N^2", "BCF d_N^2 log N"]))
        fit = None
        if N >= 50:
            lo = N // 10
            C, c = criteria.log_fit(v, lo)
            fit = (C, c, lo)
            print(f"BCF fit d_N^2 log N = C + c / log N over N >= {lo}: C = {C:.5f}, c = {c:.4f}")
        if args.chart or args.bcf_chart:
            from zeta_checker import charts
        if args.chart:
            charts.baez_duarte(d, args.chart)
            print(f"wrote {args.chart}")
        if args.bcf_chart and fit:
            charts.bcf(d, v, fit, args.bcf_chart)
            print(f"wrote {args.bcf_chart}")
    return 0


def cmd_colossal(args) -> int:
    t = time.perf_counter()
    s = colossal.scan(int(args.limit))
    secs = time.perf_counter() - t
    print(f"colossally abundant N > 5040 with every prime factor <= {int(args.limit):,}")
    digits = s.log_n / math.log(10)
    print(f"  checked {s.count:,} numbers in {secs:.1f} s, largest N = 10^{digits:,.0f}")
    print(f"  Robin holds at every one: margin minus float error bound >= {s.slack:.3e}")
    print(f"  float error bound at the largest N: {s.error:.2e}")
    print(f"  smallest relative gap between consecutive critical epsilons: {s.gap:.2e}")
    D, at = s.lowest
    print(f"  lowest (e^g loglog N - sigma(N)/N) sqrt(log N) = {D:.6f} at log N = {at:.4f}")
    print(f"  Ramanujan's constant under RH: {colossal.RAMANUJAN:.6f}")
    rows = [(f"{x:.4g}", f"{y:.6f}") for x, y in s.curve[:: max(len(s.curve) // 12, 1)]]
    print(table(rows, ["log N", "D(N)"]))
    if args.chart:
        from zeta_checker import charts

        charts.colossal(s, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_riesz(args) -> int:
    t = time.perf_counter()
    zs = riesz.zeros(args.zeros)
    s = riesz.scan(args.xmax, args.points, int(args.kmax), zs)
    secs = time.perf_counter() - t
    ar, ah = riesz.amplitudes(zs)
    print(
        f"Riesz and Hardy-Littlewood functions at {args.points} points, x in [1, {args.xmax:.3g}]"
    )
    print(f"  Moebius sums up to n = {int(args.kmax):,}, explicit formula over {args.zeros} zeros")
    print(f"  sum |Gamma(1 - rho/2) / zeta'(rho)|   = {ar:.6e}")
    print(f"  sum |Gamma((1 - rho)/2) / zeta'(rho)| = {ah:.6e}")
    worst = 0.0
    for name, vals, wave in (("Riesz", s.riesz, s.riesz_wave), ("HL", s.hl, s.hl_wave)):
        ratio = max(abs(v.value - w) / v.bound for v, w in zip(vals, wave, strict=True))
        worst = max(worst, ratio)
        print(f"  {name}: largest |sum - explicit| / truncation bound = {ratio:.3f}")
    step = max(args.points // 12, 1)
    rows = [
        (
            f"{s.x[i]:.3g}",
            f"{s.riesz[i].value:.6e}",
            f"{s.riesz_wave[i]:.6e}",
            f"{s.riesz[i].bound:.1e}",
            f"{s.hl[i].value:.6e}",
            f"{s.hl_wave[i]:.6e}",
            f"{s.hl[i].bound:.1e}",
        )
        for i in range(0, args.points, step)
    ]
    print(table(rows, ["x", "Riesz", "explicit", "bound", "HL", "explicit", "bound"]))
    print(f"{secs:.1f} s")
    if args.chart:
        from zeta_checker import charts

        charts.riesz(s, zs, args.chart)
        print(f"wrote {args.chart}")
    return 0 if worst <= 1 else 1


def cmd_debruijn(args) -> int:
    xs = [2 * g for g in zeros.ordinates(args.sum)]
    rows = []
    for k in range(args.zeros):
        v, w = debruijn.velocity(0, xs[k]), debruijn.velocity_from_zeros(k, xs)
        rows.append((k + 1, mpmath.nstr(xs[k], 12), mpmath.nstr(v, 10), mpmath.nstr(w, 10)))
    print(f"zeros of H_0 and their velocity at t = 0 ({args.sum} zeros in the sum)")
    print(table(rows, ["k", "x_k(0)", "H_zz/H_z", "2 sum 1/(x_k - x_j)"]))
    ts = [args.t_min + (args.t_max - args.t_min) * i / (args.steps - 1) for i in range(args.steps)]
    back = [t for t in ts if t < 0][::-1]
    ahead = [t for t in ts if t >= 0]
    paths = debruijn.track(back, args.zeros)[::-1] + debruijn.track(ahead, args.zeros)
    rows = [
        (f"{t:+.3f}", *(mpmath.nstr(x, 9) for x in xs_t)) for t, xs_t in zip(ts, paths, strict=True)
    ]
    print(f"\nreal zeros of H_t, t from {args.t_min} to {args.t_max}")
    print(table(rows, ["t"] + [f"x_{k + 1}" for k in range(args.zeros)]))
    if args.chart:
        from zeta_checker import charts

        charts.debruijn(ts, paths, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_li(args) -> int:
    lam = li.li_coefficients(args.n, r=args.radius, m=args.points)
    gammas = zeros.ordinates(args.zeros + 1)
    sums = [li.from_zeros(n, gammas) for n in range(1, args.n + 1)]
    boxes = []
    if args.certify:
        boxes = enclose.li_enclosures(args.n, str(args.radius), args.points, args.dps)
    rows, body = [], []
    for n, x in enumerate(lam, 1):
        z = sums[n - 1]
        arch = li.archimedean(n)
        row = [n, f"{x:.12f}", f"{z.estimate - x:+.1e}", f"{z.partial:.6f}"]
        row += [f"{z.partial + z.upper:.6f}", f"{arch:.9f}", f"{x - arch:.9f}"]
        entry = {"n": n, "contour": x, "zeros": asdict(z), "archimedean": arch}
        if boxes:
            e = boxes[n - 1]
            row += [e.decimals(15)[0], mpmath.nstr(e.width, 2)]
            entry["certified"] = list(e.decimals(args.dps))
        rows.append(row)
        body.append(entry)
    head = ["n", "contour", "zeros-contour", "sum lo", "sum hi", "archimedean", "finite"]
    print(f"Li coefficients: {args.zeros} zeros, height {sums[0].height:.2f}")
    print(table(rows, head + (["certified lo", "width"] if boxes else [])))
    if boxes:
        positive = all(e.lo > 0 for e in boxes)
        print(f"\nlambda_1..lambda_{args.n} certified positive: {positive}")
    dump(args.json, body)
    return 0


def cmd_bounds(args) -> int:
    print("|f(x) - g(x)| < c sqrt(x) log^k x from a stated threshold, c = 1/8pi for Schoenfeld")
    rows = [
        (b.name, f"{b.c:.6g}", b.power, f"{b.stated:g}", f"{bounds.last_failure(b):g}", b.source)
        for b in bounds.BOUNDS
    ]
    print(table(rows, ["bound", "c", "k", "stated from", "last failure below", "source"]))
    t = time.perf_counter()
    s = bounds.scan(int(args.limit))
    secs = time.perf_counter() - t
    print(f"\nevery x in [stated threshold, {int(args.limit):,}], {secs:.1f} s")
    rows = [
        (n, f"{tr.ratio:.6f}", f"{tr.at:g}", f"{tr.rounding:.1e}") for n, tr in s.tracks.items()
    ]
    print(table(rows, ["bound", "max ratio", "at x", "float error"]))
    print(", ".join(f"{k}({int(args.limit):,}) = {v:.6f}" for k, v in s.totals.items()))
    for name, f, g in (("theta", "theta(x)", "x"), ("pi", "pi(x)", "li(x)")):
        tr = s.tracks[name]
        below = tr.above + tr.rounding < 0
        print(f"{f} - {g} <= {tr.above:.4f} at x = {tr.above_at:g}: {f} < {g} throughout: {below}")
    ks = sorted(s.tracks["psi"].decades)
    cell = {n: {k: f"{r:.4f}" for k, r in tr.decades.items()} for n, tr in s.tracks.items()}
    rows = [(f"1e{k}", *(cell[n].get(k, "-") for n in s.tracks)) for k in ks]
    print("\nlargest ratio per decade")
    print(table(rows, ["x from", *s.tracks]))
    dump(args.json, {n: asdict(tr) for n, tr in s.tracks.items()})
    if args.chart:
        from zeta_checker import charts

        charts.bounds(s, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_sharp(args) -> int:
    limit = int(args.limit)
    t = time.perf_counter()
    s = sharp.scan(limit, workers=args.workers)
    secs = time.perf_counter() - t
    print(f"every x in [2, {limit:,}], {args.workers} workers, {secs:.1f} s")
    print(", ".join(f"{k}({limit:,}) = {v:.6f}" for k, v in s.totals.items()))
    rows = []
    for name, ck in s.checks.items():
        i = ck.ineq
        if i.start > limit:
            verdict, cstar = "beyond limit", "-"
        else:
            verdict = "holds" if ck.holds else "FAILS"
            cstar = f"{ck.cstar:.6g} at {ck.worst_at:g}"
        last = "-" if ck.last is None else f"{ck.last:.12g}"
        tight = {True: "yes", False: "no", None: "-"}[ck.tight]
        rows.append((name, i.side, f"{i.c:g}", f"{i.start:g}", last, tight, cstar, verdict))
    head = ["bound", "side", "c", "stated from", "fails up to", "sharp", "c* on range", "verdict"]
    print(table(rows, head))
    for name, ck in s.checks.items():
        i = ck.ineq
        if i.kind == "pi" and i.start <= limit and not ck.holds:
            n, g = sharp.witness(i, i.start)
            print(
                f"{name}: pi({i.start:g}) = {n} by Lucy's method, "
                f"bound there {mpmath.nstr(g, 15)}, holds from {ck.last:.12g}"
            )
    print("\nsources: " + "; ".join(sorted({ck.ineq.source for ck in s.checks.values()})))
    rows = [
        (src, f"{T:.6g}", f"{sharp.buthe_range(T):.4g}")
        for src, T in (
            ("Platt 2017", sharp.PLATT_2017),
            ("Platt-Trudgian 2021", sharp.PLATT_TRUDGIAN_2021),
        )
    ]
    print("\nRH verified to height T gives Schoenfeld's bounds while 4.92 sqrt(x/log x) <= T")
    print(table(rows, ["verification", "T", "x up to"]))
    rows = [
        (src, f"{R:g}", f"{t0:g}", f"{sharp.zero_free_width(R, 3e12):.6g}")
        for src, R, t0 in sharp.ZERO_FREE
    ]
    print("\nzeta(s) != 0 for re s >= 1 - 1/(R log t)")
    print(table(rows, ["region", "R", "t from", "width at t = 3e12"]))
    dump(
        args.json,
        {
            n: {"last": ck.last, "cstar": ck.cstar, "at": ck.worst_at, "holds": ck.holds}
            for n, ck in s.checks.items()
            if ck.ineq.start <= limit
        },
    )
    if args.chart:
        from zeta_checker import charts

        charts.sharp(s, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_nicolas(args) -> int:
    limit = int(args.limit)
    t = time.perf_counter()
    s = nicolas.scan(limit)
    secs = time.perf_counter() - t
    print(f"N_k/phi(N_k) > e^gamma log log N_k at all {s.count:,} primorials with p <= {limit:,}")
    print(f"{secs:.1f} s, log(N/phi(N)) = {s.log_ratio:.9f}, log N = theta = {s.theta:.6f}")
    print(
        f"smallest margin log(N/phi(N)) - gamma - log log log N = {s.margin:.6e} at p = "
        f"{s.margin_at:,}, float error {s.error:.1e}: holds {s.holds}"
    )
    print(
        f"c(N_k) = (N/phi(N) - e^gamma log log N) sqrt(log N): largest {s.cmax:.6f} at p = "
        f"{s.cmax_at}, last above e^gamma(2 + beta) = {nicolas.LIMSUP:.6f} at p = {s.last_above:,}"
    )
    if args.chart:
        from zeta_checker import charts

        charts.nicolas(s, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_turing(args) -> int:
    t = time.perf_counter()
    run, certs = turing.count_zeros(args.height, args.every)
    secs = time.perf_counter() - t
    bad = run.bad_gram
    longest = max(b.length for b in run.blocks)
    broken = [b for b in run.blocks if not b.rosser]
    refined = sum(b.refined > 1 for b in run.blocks)
    print(f"Gram points g_-1 .. g_{run.n[-1]}, {len(bad)} bad, first {[int(n) for n in bad[:6]]}")
    print(f"{len(run.blocks)} Gram blocks, longest {longest}, {refined} needed extra points")
    print(f"Rosser's rule holds in every block: {not broken}")
    rows = []
    for c in certs:
        smooth = float(turing.theta(c.t0)) / math.pi + 1
        rows.append(
            (
                f"{c.t0:.4f}",
                c.count,
                f"{round(c.count - smooth, 4) + 0.0:+.4f}",
                f"{c.h:.2f}",
                f"{c.excess:.4f}",
            )
        )
    print("\nN(t0) - (zeros found below t0) <= excess, so N(t0) is exact when excess < 1")
    print(table(rows, ["t0", "zeros found", "S(t0)", "h", "excess bound"]))
    top = certs[-1]
    lo, hi = zeros.count_bounds(top.t0)
    print(f"\nN({top.t0:g}) = {top.count} certified: {all(c.certified for c in certs)}")
    print(f"Riemann-von Mangoldt with Trudgian's error: {float(lo):.2f} <= N <= {float(hi):.2f}")
    k = top.count
    w = run.hi[:k] - run.lo[:k]
    print(
        f"every zero below {top.t0:g} is simple and on the line; bracket widths median "
        f"{np.median(w):.1e}, widest {w.max():.1e} at {run.ordinates[np.argmax(w)]:.3f}"
    )
    print(f"{secs:.1f} s")
    body = {
        "certificates": [asdict(c) for c in certs],
        "bad_gram": [int(n) for n in bad],
        "zeros": [[float(a), float(b)] for a, b in zip(run.lo[:k], run.hi[:k], strict=True)],
    }
    dump(args.json, body)
    if args.chart:
        from zeta_checker import charts

        charts.turing(*turing.jumps(run, k), top.t0, args.chart)
        print(f"wrote {args.chart}")
    return 0 if all(c.certified for c in certs) and not broken else 1


def cmd_explicit(args) -> int:
    run, certs = turing.count_zeros(args.height)
    top = certs[0]
    if not top.certified:
        print(f"could not certify N({args.height:g})")
        return 1
    k = top.count
    gammas = run.ordinates[:k]
    print(f"{k} zeros up to height {top.t0:g}, each in a certified bracket")
    q, w = explicit.prime_powers(int(args.xmax) + 2)
    xs = np.array([10.5, 100.5, 1000.5, 10**4 + 0.5, 10**5 + 0.5, 10**6 + 0.5])
    xs = xs[xs <= args.xmax + 1]
    ks = [10, 100, 1000, k]
    exact = explicit.psi0(xs, q, w)
    diffs = {m: explicit.psi0_formula(xs, gammas[:m]) - exact for m in ks}
    rows = [
        (f"{x:.1f}", f"{v:.4f}", *(f"{diffs[m][i]:+.4f}" for m in ks))
        for i, (x, v) in enumerate(zip(xs, exact, strict=True))
    ]
    print("\nformula minus psi0(x), with K zeros")
    print(table(rows, ["x", "psi0(x)", *(f"K={m}" for m in ks)]))
    x = np.geomspace(2, args.xmax, args.points)
    chk = explicit.check_psi1(x, run.lo[:k], run.hi[:k], top.t0)
    rh, unc = chk.ratio(0.5), chk.ratio(1.0)
    rows = []
    decade = np.minimum(np.floor(np.log10(x)), math.ceil(math.log10(args.xmax)) - 1)
    for d in range(int(decade.max()) + 1):
        sel = decade == d
        if sel.any():
            i = np.flatnonzero(sel)[np.argmax(np.abs(chk.residual[sel]))]
            rows.append(
                (
                    f"1e{d}",
                    f"{chk.residual[i]:+.3e}",
                    f"{chk.allowance[i]:.1e}",
                    f"{rh[sel].max():.4f}",
                    f"{unc[sel].max():.2e}",
                )
            )
    print(f"\npsi1(x) = int_0^x psi against its formula at {args.points} x in [2, {args.xmax:g}]")
    print(f"sum over zeros above the height of 1/gamma^2 <= {chk.tail:.4e}")
    print(table(rows, ["x from", "worst residual", "allowance", "ratio, RH tail", "ratio, beta<1"]))
    print(f"inside the bound with the RH tail: {chk.holds(0.5)}, with beta < 1: {chk.holds(1.0)}")
    body = {
        "zeros": k,
        "height": top.t0,
        "tail": chk.tail,
        "psi0": {"x": xs.tolist(), "value": exact.tolist()}
        | {f"K={m}": d.tolist() for m, d in diffs.items()},
        "x": x.tolist(),
        "residual": chk.residual.tolist(),
        "allowance": chk.allowance.tolist(),
    }
    dump(args.json, body)
    if args.chart:
        from zeta_checker import charts

        xl = np.linspace(2, args.small, 4000)
        q1, w1 = explicit.prime_powers(int(args.small) + 2)
        curves = {m: explicit.psi0_formula(xl, gammas[:m]) for m in (10, 100, k)}
        charts.explicit(xl, explicit.psi0(xl, q1, w1), curves, chk, args.chart)
        print(f"wrote {args.chart}")
    return 0 if chk.holds(1.0) else 1


def cmd_bias(args) -> int:
    run, certs = turing.count_zeros(args.height)
    top = certs[0]
    if not top.certified:
        print(f"could not certify N({args.height:g})")
        return 1
    k = top.count
    t0 = time.perf_counter()
    turing.tighten(run, np.arange(k), args.width, args.workers)
    g, w = run.ordinates[:k], (run.hi - run.lo)[:k]
    print(
        f"{k} zeros up to height {top.t0:g}, brackets tightened to {w.max():.1e}"
        f" ({time.perf_counter() - t0:.0f} s)"
    )
    ks = [m for m in (100, 1000) if m < k] + [k]
    lead_k = min(1000, k)

    xs = 10.0 ** np.arange(2, int(math.log10(args.xmax)) + 1) + 0.5
    pis = [sharp.prime_count(int(x)) for x in xs]
    rows, table_rows = [], []
    for x, p in zip(xs, pis, strict=True):
        e = float(bias.normalized(x, p))
        lead = float(bias.zero_sum(math.log(x), g[:lead_k])[0])
        rf = {m: float(bias.riemann_pi(x, g[:m])[0]) - p for m in ks}
        rows.append(
            {"x": x, "pi": p, "E": e, "lead": lead, "riemann": {str(m): v for m, v in rf.items()}}
        )
        table_rows.append(
            (
                f"1e{round(math.log10(x))}",
                f"{p:,}",
                f"{float(bias.li(x)) - p:.1f}",
                f"{e:+.4f}",
                f"{lead:+.4f}",
                *(f"{rf[m]:+.3f}" for m in ks),
            )
        )
    print("\npi(x) against li(x), E(x) = (pi - li) log x / sqrt x, and Riemann's formula")
    head = ["x", "pi(x)", "li - pi", "E(x)", "-1 - sum", *(f"R, K={m}" for m in ks)]
    print(table(table_rows, head))

    grid = np.geomspace(100, args.xmax, args.points)
    exact = np.array([float(bias.normalized(x, sharp.prime_count(int(x)))) for x in grid])
    i = int(np.argmax(exact))
    print(
        f"largest E(x) at {args.points} points to {args.xmax:g}: {exact[i]:+.4f} at {grid[i]:.4g}"
    )

    print("\nlogarithmic density of {x : pi(x) > li(x)}, Rubinstein-Sarnak under RH and LI")
    laws = {m: bias.Law.of(g[:m]) for m in ks}
    dens = {m: law.above() for m, law in laws.items()}
    for m, law in laws.items():
        print(f"  K = {m:>6,}: delta = {dens[m]:.4e}, Gaussian tail variance {law.tail:.3e}")
    partial = float(np.sum(laws[k].r ** 2)) / 2
    print(
        f"  variance: sum over {k} zeros {partial:.8f} + tail {bias.variance_tail(top.t0):.3e}"
        f" = {partial + bias.variance_tail(top.t0):.8f} against 2 + gamma - log 4 pi"
        f" = {criteria.LANDREAU_RICHARD:.8f}"
    )

    lo, hi = bias.BAYS_HUDSON - args.span, bias.BAYS_HUDSON + args.span
    near = {}
    print(f"\n-1 - sum over |gamma| <= T of x^(i gamma)/rho near log x = {bias.BAYS_HUDSON}")
    for m in sorted({m for m in (*ks, 300, 3000) if m <= k}):
        yp, sp = bias.peak(lo, hi, g[:m])
        a = float(bias.allowance(yp, g[:m], w[:m])[0])
        near[m] = {"y": yp, "max": sp, "allowance": a}
        print(f"  K = {m:>6,}: max {sp:+.5f} at {yp:.6f}, allowance {a:.1e}")
    alpha = (top.t0 / 4) ** 2
    taper = bias.lehman(g, alpha)
    at = float(bias.zero_sum(bias.BAYS_HUDSON, g, taper)[0])
    yl, sl = bias.peak(lo, hi, g, taper)
    print(
        f"  Lehman weights exp(-gamma^2 / 2 alpha), alpha = {alpha:.3g}: {at:+.5f} at"
        f" {bias.BAYS_HUDSON}, max {sl:+.5f} at {yl:.6f}"
    )
    scan_y = np.arange(5.0, args.scan, 1e-3)
    scan = bias.zero_sum(scan_y, g[:lead_k])
    j = int(np.argmax(scan))
    print(
        f"  largest value on [5, {args.scan:g}] with K = {lead_k}:"
        f" {scan[j]:+.5f} at {scan_y[j]:.3f}"
    )

    body = {
        "zeros": k,
        "height": top.t0,
        "width": float(w.max()),
        "decades": rows,
        "grid": {"x": grid.tolist(), "E": exact.tolist()},
        "density": {str(m): d for m, d in dens.items()},
        "variance": {"partial": partial, "tail": bias.variance_tail(top.t0)},
        "skewes": {str(m): v for m, v in near.items()},
        "lehman": {"alpha": alpha, "at": at, "y": yl, "max": sl},
        "scan": {"to": args.scan, "max": float(scan[j]), "at": float(scan_y[j])},
    }
    dump(args.json, body)
    if args.chart:
        from zeta_checker import charts

        dense = np.geomspace(100, args.xmax, 4000)
        few = min(100, k)
        curves = {few: bias.normalized(dense, bias.riemann_pi(dense, g[:few]))}
        y = np.linspace(lo, hi, 8001)
        sk = {m: bias.zero_sum(y, g[:m]) for m in sorted({lead_k, min(3000, k), k})}
        charts.bias(grid, exact, dense, curves, y, sk, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_race(args) -> int:
    q = args.mod
    chi = lfunc.Character(-q)
    a, b = 1, q - 1
    t = time.perf_counter()
    run, certs = lfunc.count_zeros(chi, args.height)
    cert = certs[0]
    k = cert.count
    g = run.ordinates[:k]
    w = run.hi[:k] - run.lo[:k]
    print(
        f"L(s, chi_{chi.d}): N({cert.t0:g}) = {k} by Turing's method, excess {cert.excess:.3f}, "
        f"certified: {cert.certified}"
    )
    if not cert.certified:
        return 1
    print(
        f"first zeros {', '.join(f'{x:.10f}' for x in g[:3])}; brackets at most {w.max():.1e} "
        f"wide; {time.perf_counter() - t:.1f} s"
    )
    var = chi.variance()
    law = bias.Law.of(g, var)
    partial = var - law.tail
    print(
        f"sum over zeros of 1/|rho|^2: {partial:.6f} from {k} zeros, {var:.6f} from "
        f"log(q/pi) + psi((1+a)/2) + 2 L'/L(1)"
    )
    delta = law.above(1.0)
    print(
        f"Rubinstein-Sarnak density delta({q};{b},{a}) = {delta:.6f} under GRH and LI "
        f"(published {RS_PUBLISHED[q]})"
    )

    t = time.perf_counter()
    limit = int(args.limit)
    grid = np.unique(np.geomspace(1e3, limit, args.points).astype(np.int64))
    checks = [race.gap_middle(10**j) for j in range(3, 6) if 10**j + 2000 <= limit]
    rs = race.scan(q, a, b, limit, samples=[*grid, *checks], workers=args.workers)
    secs = time.perf_counter() - t
    print(
        f"\npi(x;{q},{a}) and pi(x;{q},{b}) to {limit:.3g} in {secs:.1f} s on {args.workers} "
        f"workers ({secs * args.workers / limit * 1e9:.2f} ns per integer per worker)"
    )
    print(
        f"pi({limit:.3g};{q},{a}) = {rs.count_a:,}, pi({limit:.3g};{q},{b}) = {rs.count_b:,}, "
        f"pi({limit:.3g}) = {rs.primes:,}"
    )
    n = round(math.log10(limit))
    if 10**n == limit and n in race.CLASS_COUNTS[q, a]:
        pub = race.CLASS_COUNTS[q, a][n], race.CLASS_COUNTS[q, b][n]
        print(f"OEIS: {pub[0]:,} and {pub[1]:,}, equal: {pub == (rs.count_a, rs.count_b)}")
    print(f"{len(rs.regions)} regions where class {a} leads, covering {rs.below:,} integers")
    if rs.regions:
        first = rs.regions[0][0], rs.ranks[0]
        lead = f"first lead change at {first[0]:,}, prime number {first[1]:,}"
        if q in race.FIRST_LEAD:
            lead += f" (Bays-Hudson, OEIS A096630: {race.FIRST_LEAD[q] == first})"
        print(lead)
        rows = [(s, e - 1, n, size) for s, e, n, size in race.clusters(rs.regions)]
        print("clusters (a region starting before twice the previous end joins it):")
        print(table(rows, ["first x", "last x", "regions", "integers"]))
        big = max(rs.regions, key=lambda r: r[1] - r[0])
        print(f"longest region: {big[0]:,} to {big[1] - 1:,} ({big[1] - big[0]:,} integers)")
        print(f"largest lead of class {a}: {-rs.bottom[0]:,} at {rs.bottom[1]:,}")
        if args.region_chart:
            from zeta_checker import charts

            s, e = rows[0][0], rows[0][1] + 1
            pad = (e - s) // 4 + 1
            lo, hi = max(2, s - pad), min(e + pad, limit + 1)
            edges, low, high = race.envelope(q, a, b, lo, hi, -race.net(q, a, b, lo, s), 1500)
            charts.race_region(q, a, b, edges, low, high, s, args.region_chart)
            print(f"wrote {args.region_chart}")
    print(
        f"ties on {rs.ties:,} integers; logarithmic share with class {b} ahead or level on "
        f"[2, {limit:.3g}]: {rs.log_density:.6f}"
    )
    print(
        f"E(x) = (pi(x;{q},{b}) - pi(x;{q},{a})) log x / sqrt x from x = {race.E_FROM}: "
        f"max {rs.e_top[0]:.4f} at {rs.e_top[1]:,}, min {rs.e_bottom[0]:.4f} at {rs.e_bottom[1]:,}"
    )

    ks = [k // 4, k // 2, k]
    rows = []
    for x in checks:
        exact = race.exact_Pi(x, -rs.samples[x], chi)
        diffs = [float(race.explicit_Pi(x, g[:m], chi)[0]) - exact for m in ks]
        rows.append((x, f"{exact:.4f}", *(f"{d:+.4f}" for d in diffs)))
    print("\nPi(x, chi) = sum chi(p^k)/k against -sum li(x^rho) + log L(0, chi) + trivial zeros")
    print("at the middle of the widest prime gap after 10^j; formula minus primes with m zeros")
    print(table(rows, ["x", "Pi(x, chi)", *(f"m = {m}" for m in ks)]))

    xs = grid.astype(float)
    e = np.array([rs.samples[int(x)] for x in grid]) * np.log(xs) / np.sqrt(xs)
    pred = -bias.zero_sum(np.log(xs), g)
    u = np.linspace(-1.2, 3.2, 801)
    pdf = law.pdf(u, 1.0)
    body = {
        "q": q,
        "a": a,
        "b": b,
        "limit": limit,
        "certificate": asdict(cert),
        "zeros": [[float(x), float(y)] for x, y in zip(run.lo[:k], run.hi[:k], strict=True)],
        "variance": var,
        "density": delta,
        "seconds": secs,
        "workers": args.workers,
        "counts": [rs.count_a, rs.count_b, rs.primes],
        "regions": rs.regions,
        "ranks": rs.ranks,
        "below": rs.below,
        "ties": int(rs.ties),
        "log_density": rs.log_density,
        "e_top": [float(rs.e_top[0]), int(rs.e_top[1])],
        "e_bottom": [float(rs.e_bottom[0]), int(rs.e_bottom[1])],
        "explicit": rows,
        "curve": {"x": grid.tolist(), "E": e.tolist(), "pred": pred.tolist()},
        "law": {"u": u.tolist(), "pdf": pdf.tolist()},
    }
    dump(args.json, body)
    if args.chart:
        from zeta_checker import charts

        charts.race(q, a, b, xs, e, pred, k, u, pdf, delta, args.chart)
        print(f"wrote {args.chart}")
    return 0


def _orders(q: int, r: int) -> list[tuple[int, ...]]:
    return [o for s in combinations(multirace.units(q), r) for o in permutations(s)]


def cmd_multirace(args) -> int:
    q = args.mod
    t = time.perf_counter()
    zeros = {}
    for d in multirace.MODULI[q]:
        run, certs = lfunc.count_zeros(lfunc.Character(d), args.height)
        cert = certs[0]
        print(f"L(s, chi_{d}): N({cert.t0:g}) = {cert.count}, certified: {cert.certified}")
        if not cert.certified:
            return 1
        zeros[d] = run.ordinates[: cert.count]
    game = multirace.game(q, zeros)
    pub = multirace.PUBLISHED[q]
    dens = {o: game.pair(*o) for o in _orders(q, 2)}
    for r in (3, 4):
        dens |= {o: game.density(o) for o in _orders(q, r)}
    print(f"{time.perf_counter() - t:.1f} s for the zeros and {len(dens)} densities")

    four = [o for o in dens if len(o) == 4]
    total = sum(dens[o] for o in four)
    drift = max(
        abs(sum(dens[o] for o in four if o.index(a) < o.index(b)) - dens[(a, b)])
        for a, b in _orders(q, 2)
    )
    print(f"sum of the {len(four)} four-way densities minus 1: {total - 1:+.1e}")
    print(f"four-way densities summed to each pair, against the 1-D pair integral: {drift:.1e}")
    rows = [
        (multirace.name(o), f"{dens[o]:.7f}", f"{pub[o]:.7f}", f"{dens[o] - pub[o]:+.1e}")
        for o in dens
        if o in pub
    ]
    print(f"\nagainst Feuerverger-Martin 2000 ({len(rows)} published values)")
    print(table(rows, ["order", "delta", "published", "diff"]))
    worst = max((abs(dens[o] - pub[o]) for o in pub), default=0.0)
    print(f"largest difference {worst:.1e}")

    t = time.perf_counter()
    limit = int(args.limit)
    sc = multirace.scan(q, limit, workers=args.workers)
    print(f"\npi(x;{q},a) for a in {sc.classes} to {limit:.3g} in {time.perf_counter() - t:.1f} s")
    print(f"counts {', '.join(f'{n:,}' for n in sc.counts)}")
    rows = []
    for o in sorted(four, key=lambda o: -dens[o]):
        seen = sc.first.get(o)
        rows.append(
            (
                multirace.name(o),
                f"{dens[o]:.7f}",
                f"{sc.share(o):.4f}",
                f"{seen:,}" if seen else "never",
            )
        )
    print(f"\nfour-way orderings: density under GRH and LI, log share of [2, {limit:.3g}]")
    print(table(rows, ["order", "delta", "observed", "first x"]))
    print(f"ties: log share {sc.ties / math.log((limit + 1) / 2):.4f}")

    body = {
        "counts": {d: len(z) for d, z in zeros.items()},
        "densities": {multirace.name(o): v for o, v in dens.items()},
        "published": worst,
        "sum": total,
        "scan": {
            "limit": limit,
            "counts": sc.counts,
            "share": {multirace.name(o): sc.share(o) for o in four},
            "first": {multirace.name(o): x for o, x in sc.first.items()},
        },
    }
    dump(args.json, body)
    if args.chart:
        from zeta_checker import charts

        charts.multirace(q, four, dens, pub, sc, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_inequity(args) -> int:
    t = time.perf_counter()
    prims = inequity.primitives(args.qmax, args.height, args.workers)
    bad = [p.label for p in prims.values() if not p.certified]
    zs = sum(len(p.gammas) for p in prims.values())
    print(
        f"{len(prims)} primitive characters with conductor <= {args.qmax}, {zs:,} zeros to "
        f"height {args.height:g}, all certified: {not bad} ({time.perf_counter() - t:.1f} s)"
    )
    if bad:
        print(f"not certified: {', '.join(bad)}")
        return 1
    T = args.height
    drift = max(
        abs(2 * p.b - p.P - prims[p.mate].P - inequity.tail(p.q, T)) for p in prims.values()
    )
    print(
        f"b(chi) from L'/L(1, chi) against the zeros plus the Riemann-von Mangoldt tail "
        f"above {T:g}: largest gap {drift:.1e}"
    )

    t = time.perf_counter()
    races, worst_v = [], 0.0
    for q in range(3, args.qmax + 1):
        if q % 4 == 2:
            continue
        mod = inequity.Modulus(q, prims)
        for rc in mod.races():
            races.append(rc)
            worst_v = max(worst_v, abs(mod.closed_V(rc.r) - rc.V) / rc.V)
    print(
        f"{len(races)} distinct densities delta(q;a,1), a a nonsquare, "
        f"in {time.perf_counter() - t:.1f} s"
    )
    print(f"V(q;a,1) against Fiorilli-Martin Theorem 1.4 (arithmetic closed form): {worst_v:.1e}")

    found = {(rc.q, rc.r): rc.delta for rc in races}
    rows8 = [row for row in inequity.TABLE8 if row[0] <= args.qmax]
    diff = max((abs(found[(q, a)] - d) for q, a, _, d in rows8), default=0.0)
    above = {k for k, v in found.items() if v > inequity.CUTOFF}
    listed = {(q, x) for q, a, ai, _ in rows8 for x in (a, ai)}
    print(
        f"\nFiorilli-Martin 2013 Table 8 (top 120 races), {len(rows8)} rows with q <= {args.qmax}: "
        f"largest difference {diff:.1e}; races above {inequity.CUTOFF} here {len(above)}, "
        f"listed {len(listed)}, same set: {above == listed}"
    )
    print(f"densities above 9/10 with q <= {args.qmax}: {sum(v > 0.9 for v in found.values())}")
    rows = [(q, a, f"{found[(q, a)]:.7f}", f"{d:.6f}") for q, a, _, d in rows8[: args.top]]
    print(table(rows, ["q", "a", "delta(q;a,1)", "Table 8"]))

    u = np.array([rc.rho**2 / rc.V for rc in races])
    errs = np.array([[abs(rc.series(K) - rc.delta) for K in range(args.terms)] for rc in races])
    small = u < args.small
    print(
        f"\nFiorilli-Martin series to order K minus the exact density, {int(small.sum())} races "
        f"with rho^2/V < {args.small}"
    )
    if small.any():
        rows = []
        for K in range(args.terms):
            e = errs[small, K]
            rows.append((K, f"{np.median(e):.1e}", f"{np.quantile(e, 0.9):.1e}", f"{e.max():.1e}"))
        print(table(rows, ["K", "median", "90%", "max"]))
    stuck = [rc for i, rc in enumerate(races) if small[i] and errs[i].min() > args.stall]
    if stuck:
        rows = []
        for rc in stuck:
            ws = inequity.Modulus(rc.q, prims).weights(rc.r)
            g1, label = min((p.gammas[0], p.label) for p, w in ws if w)
            rows.append((rc.q, rc.r, f"{rc.delta:.6f}", f"{rc.leading:.6f}", f"{g1:.4f}", label))
        print(f"races where no order gets within {args.stall}, with their lowest zero")
        print(table(rows, ["q", "a", "delta", "leading", "gamma_1", "character"]))

    body = {
        "height": T,
        "characters": len(prims),
        "zeros": zs,
        "b_gap": drift,
        "closed_V": worst_v,
        "table8": diff,
        "races": [
            {
                "q": rc.q,
                "a": rc.r,
                "rho": rc.rho,
                "V": rc.V,
                "delta": rc.delta,
                "series": [rc.series(K) for K in range(args.terms)],
            }
            for rc in races
        ],
    }
    dump(args.json, body)
    if args.chart:
        from zeta_checker import charts

        charts.inequity(races, errs, u, args.qmax, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_grh(args) -> int:
    start = time.perf_counter()
    rows = []
    for c in grh.sweep(args.qmax, args.height, args.workers, args.qmin):
        rows.append(c)
        if not c.certified:
            print(f"{c.label}: N = {c.count}, excess {c.excess:.3f}, not certified")
    bad = [c for c in rows if not c.certified]
    zeros_total = sum(c.count for c in rows)
    low = min(rows, key=lambda c: c.first[1])
    central = min(rows, key=lambda c: c.central)
    worst = max(rows, key=lambda c: c.excess)
    real = sum(c.order <= 2 for c in rows)
    print(
        f"{len(rows)} primitive characters with {args.qmin} <= q <= {args.qmax} "
        f"({real} real, {len(rows) - real} complex), height {args.height:g}"
    )
    print(
        f"certified by Turing's method: {len(rows) - len(bad)}; zeros on the line: {zeros_total:,}"
    )
    print(
        f"largest excess {worst.excess:.3f} ({worst.label}); "
        f"|S(T)| at most {max(abs(c.S) for c in rows):.3f}"
    )
    print(f"lowest first zero in [{low.first[0]:.4f}, {low.first[1]:.4f}] ({low.label})")
    print(f"smallest |L(1/2, chi)| = {central.central:.6f} ({central.label})")
    print(f"{time.perf_counter() - start:.0f} s on {args.workers} workers")
    dump(args.json, [c.row() for c in rows])
    return 1 if bad else 0


def cmd_dh(args) -> int:
    f, enc = dh.series(), dh.enclosure()
    s = mpmath.mpc(0.3, 7.1)
    gap = abs(dh.completed(s) - dh.completed(1 - s))
    print(
        f"kappa = {dh.KAPPA:.15f}; |Lambda(s) - Lambda(1 - s)| = {float(gap):.1e} at s = 0.3 + 7.1i"
    )
    _, certs = lfunc.count_zeros(f, args.height, every=args.every)
    print(
        table([[f"{c.t0:.2f}", c.count, f"{c.excess:.3f}"] for c in certs], ["t0", "N", "excess"])
    )
    start = time.perf_counter()
    found = []
    for lo, hi in dh.windows(certs):
        for b in argument.locate(enc, 0.5 + args.gap, 2.0, lo, hi, args.size):
            z = dh.refine(b.center)
            inside = b.x0 < z.real < b.x1 and b.y0 < z.imag < b.y1
            m = dh.mirror(z)
            r = args.size / 2
            twin = argument.winding(enc, m.real - r, m.real + r, m.imag - r, m.imag + r).count
            found.append(
                {
                    "box": [b.x0, b.x1, b.y0, b.y1],
                    "count": b.count,
                    "zero": [z.real, z.imag],
                    "inside": inside,
                    "mirror_count": twin,
                }
            )
            print(
                f"box [{b.x0:.4f}, {b.x1:.4f}] x [{b.y0:.4f}, {b.y1:.4f}] holds {b.count} zero; "
                f"Newton: {z.real:.6f} + {z.imag:.6f}i (inside: {inside}); mirror box holds {twin}"
            )
    deficit = math.floor(certs[-1].excess)
    print(
        f"{len(found)} zeros right of the line below {args.height:g} by the argument principle "
        f"({time.perf_counter() - start:.0f} s); Turing deficit at {certs[-1].t0:g}: {deficit}"
    )
    dump(args.json, {"kappa": dh.KAPPA, "certificates": [asdict(c) for c in certs], "zeros": found})
    if args.chart:
        from zeta_checker import charts

        control = next(c for c in chars.primitive(5) if c(2) == 1j).series()
        _, ctrl = lfunc.count_zeros(control, args.height, every=args.every)
        charts.dh(certs, ctrl, [z["zero"][1] for z in found], args.chart)
        print(f"wrote {args.chart}")
    return 0 if 2 * len(found) == deficit and all(z["inside"] for z in found) else 1


def cmd_classno(args) -> int:
    start = time.perf_counter()
    rows = list(classno.sweep(args.max, args.workers))
    bad = [c for c in rows if not c.ok]
    neg = [c for c in rows if c.d < 0]
    pos = [c for c in rows if c.d > 0]
    print(
        f"{len(rows):,} fundamental discriminants with |d| <= {args.max:,} "
        f"({len(neg):,} negative, {len(pos):,} positive)"
    )
    print(
        f"h from reduced forms equals the analytic formula within its bound: "
        f"{len(rows) - len(bad):,}"
    )
    for c in bad:
        print(f"  d = {c.d}: h = {c.h}, formula {c.analytic:.9f} +- {c.bound:.1e}")
    worst = max(rows, key=lambda c: abs(c.analytic - c.h))
    print(
        f"largest |formula - h| = {abs(worst.analytic - worst.h):.2e} "
        f"(d = {worst.d}, h = {worst.h}); "
        f"largest bound {max(c.bound for c in rows):.2e}"
    )
    gap = max(rows, key=lambda c: abs(c.L1 - c.smooth))
    print(
        f"L(1, chi_d) by Euler-Maclaurin against the incomplete gamma series: "
        f"largest gap {abs(gap.L1 - gap.smooth):.2e} (d = {gap.d})"
    )
    minus = sum(c.norm == -1 for c in pos)
    print(
        f"real fields: unit of norm -1 for {minus:,} of {len(pos):,}; "
        f"h = 1 for {sum(c.h == 1 for c in pos):,}; "
        f"narrow class number twice h for {sum(c.narrow == 2 * c.h for c in pos):,}"
    )
    top = max(neg, key=lambda c: c.h)
    print(f"largest class numbers: h({top.d}) = {top.h}", end="")
    if pos:
        top = max(pos, key=lambda c: c.h)
        print(f", h({top.d}) = {top.h} with R = {top.R:.4f}", end="")
    print()
    found = classno.counts(rows)
    ref = {h: n for h, (n, d) in classno.WATKINS.items() if d <= args.max}
    off = {h: (found.get(h, 0), n) for h, n in ref.items() if found.get(h, 0) != n}
    print(
        f"Watkins (2004) Table 4, h with every field inside the range: "
        f"{len(ref) - len(off)} of {len(ref)} counts agree"
    )
    for h, (got, want) in off.items():
        print(f"  h = {h}: {got} found, {want} published")
    print(f"{time.perf_counter() - start:.0f} s on {args.workers} workers")
    if args.chart:
        from zeta_checker import charts

        charts.classno(rows, args.chart)
    dump(args.json, [c.row() for c in rows])
    return 1 if bad or off else 0


def cmd_lehmer(args) -> int:
    start = time.perf_counter()
    run, certs = turing.count_zeros(args.height)
    top = certs[0]
    if not top.certified:
        print(f"could not certify N({args.height:g})")
        return 1
    k = top.count
    lo, hi = run.lo[:k], run.hi[:k]
    found = [p for p in lehmer.pairs(lo, hi, top.t0) if p.lehmer]
    best = sorted(found, key=lambda p: p.score)[: args.top]
    run.lo, run.hi = lo.copy(), hi.copy()
    turing.tighten(run, sorted({i for p in best for i in (p.k - 1, p.k)}), 1e-9, args.workers)
    ps = lehmer.pairs(run.lo, run.hi, top.t0)
    found = [p for p in ps if p.lehmer]
    low = sum(1 for p in found if p.lo + p.gap < 1000)
    print(f"N({top.t0:g}) = {k} certified; {len(found)} Lehmer pairs (Delta^2 g < 4/5)")
    print(f"pairs with both zeros below 1000: {low} (Stopple 2015: 29)")
    best = sorted(found, key=lambda p: p.score)[: args.top]
    rows = [
        (p.k, f"{p.lo:.6f}", f"{p.gap:.6f}", f"{p.g:.4f}", f"{p.score:.6f}", f"{p.bound:.4e}")
        for p in best
    ]
    print(table(rows, ["k", "gamma_k", "Delta", "g", "Delta^2 g", "lambda"]))
    print(f"best: Lambda >= {best[0].bound:.4e} from zeros {best[0].k} and {best[0].k + 1}")
    for k in args.collide:
        p = next(p for p in found if p.k == k)
        gone, a, b = lehmer.collision(p, args.workers)
        print(
            f"zeros {k} and {k + 1} under the heat flow: at t = {p.bound:.4f} "
            f"{'they are gone' if gone else 'still real'}, collide for t in [{a:.4f}, {b:.4f}]"
        )
    print(f"{time.perf_counter() - start:.1f} s")
    dump(args.json, {"T": top.t0, "N": k, "pairs": [p.row() for p in found]})
    if args.chart:
        from zeta_checker import charts

        charts.lehmer(ps, top.t0, args.chart)
        print(f"wrote {args.chart}")
    return 0


def cmd_realzeros(args) -> int:
    start = time.perf_counter()
    rows = list(realzeros.sweep(classno.fundamentals(args.max), args.workers))
    bad = [c for c in rows if not c.certified]
    print(
        f"{len(rows):,} real primitive characters chi_d with |d| <= {args.max:,}: "
        f"L(sigma, chi_d) > 0 on [1/2, 1] certified for {len(rows) - len(bad):,}, "
        f"so no real zeros in (0, 1)"
    )
    for c in bad:
        print(f"  d = {c.d}: not certified")
    low = min(rows, key=lambda c: c.margin)
    half = min(rows, key=lambda c: c.half)
    print(f"smallest certified lower bound for L on [1/2, 1]: {low.margin:.6f} (d = {low.d})")
    print(f"smallest L(1/2, chi_d) = {half.half:.6f} (d = {half.d})")
    print(
        f"intervals per character: at most {max(c.intervals for c in rows)}; "
        f"evaluation points {sum(c.evals for c in rows):,}"
    )
    print(f"{time.perf_counter() - start:.1f} s on {args.workers} workers")
    dump(args.json, [c.row() for c in rows])
    return 1 if bad else 0


def cmd_lowzeros(args) -> int:
    start = time.perf_counter()
    ds = [d for d in classno.fundamentals(args.max) if abs(d) >= args.min]
    rows = list(lowzeros.sweep(ds, args.xmax, args.workers))
    total = sum(len(r.x) for r in rows)
    print(
        f"{len(rows):,} real characters chi_d with {args.min:,} <= |d| <= {args.max:,}: "
        f"{total:,} zeros with unfolded height x = theta(gamma)/pi below {args.xmax:g}"
    )
    print(
        f"one-level density with phi = sinc^4: symplectic {lowzeros.FEJER2_USP:.4f}, "
        f"no repulsion {lowzeros.FEJER2_FLAT:.4f}"
    )
    out, fits = [], []
    for sign, name in ((-1, "d < 0"), (1, "d > 0")):
        pts = lowzeros.means(rows, args.min, args.max + 1, sign)
        for m, v, e, n in pts:
            out.append((f"{m:,.0f}", name, n, f"{v:.4f} +- {e:.4f}"))
        if len(pts) > 2:
            fits.append((name, *lowzeros.extrapolate(pts)))
    print(table(out, ["|d| (bin centre)", "sign", "characters", "mean of 2 sum phi(x)"]))
    for name, A, B, eA in fits:
        print(f"fit A + B/log|d| for {name}: A = {A:.4f} +- {eA:.4f}, B = {B:.3f}")
    edges = np.linspace(0, args.xmax, int(10 * args.xmax) + 1)
    x = np.concatenate([np.array(r.x) for r in rows])
    seen = np.histogram(x, edges)[0] / len(rows) / np.diff(edges)
    print(
        f"density of unfolded zeros on [0, {edges[1]:g}): {seen[0]:.4f} "
        f"(symplectic {lowzeros.expected(0, edges[1]):.4f}, flat 1); "
        f"zeros per character below x = {args.xmax:g}: {total / len(rows):.3f}"
    )
    print(f"{time.perf_counter() - start:.0f} s on {args.workers} workers")
    if args.chart:
        from zeta_checker import charts

        charts.lowzeros(rows, edges, seen, args.chart)
    dump(args.json, [asdict(r) for r in rows])
    return 0


def cmd_pages(args) -> int:
    about = {k: v for k, v in (("source", args.graph_source), ("label", args.graph_label)) if v}
    sizes = pages.build(args.out, args.race or [], args.inequity, args.graph, about)
    print(table([(k, f"{v:,}") for k, v in sizes.items()], ["file", "bytes"]))
    return 0


def cmd_judge(args) -> int:
    out = judge.run(args.cases, args.root, shlex.split(args.comparator), args.suite, args.nanoda)
    rows = [
        (
            o.case.suite,
            o.case.solution,
            o.case.expect if o.case.expect == judge.ACCEPT else "reject",
            "accept" if o.accepted else "reject",
            "yes" if o.matched else "NO",
            " ".join(f"{k}:{'ok' if v else 'no'}" for k, v in o.kernels.items()) or "-",
            f"{o.seconds:.0f}",
            ",".join(o.hatches) or "-",
        )
        for o in out
    ]
    head = ["suite", "solution", "expected", "comparator", "as expected", "kernels", "s"]
    print(table(rows, [*head, "static scan"]))
    for o in out:
        print(f"{o.case.solution}: {o.reason}")
    dump(args.json, [asdict(o) for o in out])
    return 0 if all(o.matched for o in out) else 1


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="zeta-checker")
    p.add_argument(
        "-w",
        "--workspace",
        type=Path,
        default=Path(os.environ.get("ZETA_CHECKER_WORKSPACE", "workspace")),
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("fetch", help="download the sources and check them against the manifest")
    s.add_argument("--manifest", type=Path, default=Path("manifest.json"))
    s.add_argument("--record", action="store_true", help="store hashes of new files")
    s.add_argument("--upstream", action="store_true", help="compare server headers only")
    s.add_argument("--rehash", action="store_true", help="hash the remote files again")
    s.set_defaults(run=cmd_fetch)

    s = sub.add_parser("extract", help="check the split tarball and extract it")
    s.add_argument("--stem", default="lean.tar.gz")
    s.add_argument("--into", default="alpoge_lean")
    s.add_argument("--list", action="store_true", help="check members without extracting")
    s.add_argument("--manifest", type=Path, default=Path("manifest.json"))
    s.add_argument("--record", action="store_true", help="store the joined hash if missing")
    s.set_defaults(run=cmd_extract)

    s = sub.add_parser("inventory", help="files, lines and bytes by extension and directory")
    s.add_argument("root", type=Path)
    s.add_argument("--depth", type=int, default=2)
    s.add_argument("--json", type=Path)
    s.add_argument("--archive", type=Path, help="read files from STEM.partNN")
    s.add_argument("--under", default="", help="archive folder that holds the tree")
    s.set_defaults(run=cmd_inventory)

    s = sub.add_parser("pdftext", help="page-numbered text and outline of PDFs")
    s.add_argument("pdf", type=Path, nargs="+")
    s.add_argument("--engine", choices=["auto", "pypdf", "pdftotext"], default="auto")
    s.add_argument("--out", type=Path)
    s.set_defaults(run=cmd_pdftext)

    s = sub.add_parser("find", help="search extracted text, printing page numbers")
    s.add_argument("text", type=Path)
    s.add_argument("pattern")
    s.add_argument("--limit", type=int, default=50)
    s.set_defaults(run=cmd_find)

    s = sub.add_parser("manuscript", help="numbered results, cross-references and markers")
    s.add_argument("text", type=Path, help="page-numbered text from pdftext")
    s.add_argument("--index", action="store_true", help="print every numbered result")
    s.add_argument("--top", type=int, default=15)
    s.add_argument("--json", type=Path)
    s.add_argument("--main", help="number of the main result, e.g. 1.1")
    s.set_defaults(run=cmd_manuscript)

    s = sub.add_parser("tex", help="theorem graph, proofs and markers from LaTeX source")
    s.add_argument("main_tex", type=Path)
    s.add_argument("--index", action="store_true")
    s.add_argument("--main", help="label of the main result")
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_tex)

    s = sub.add_parser("config", help="toolchain, dependencies and Lake options")
    s.add_argument("root", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_config)

    s = sub.add_parser("scan", help="escape hatches in Lean sources")
    s.add_argument("root", type=Path)
    s.add_argument("--json", type=Path)
    s.add_argument("--show", type=int, default=5)
    s.add_argument("--risk", choices=hatches.RISKS, default="medium")
    s.add_argument("--archive", type=Path, help="read .lean files from STEM.partNN")
    s.add_argument("--under", default="", help="archive folder that holds the project")
    s.set_defaults(run=cmd_scan)

    s = sub.add_parser("statements", help="top-level statements, traced to their definitions")
    s.add_argument("root", type=Path)
    s.add_argument("--module", action="append")
    s.add_argument("--json", type=Path)
    s.add_argument("--no-trace", dest="trace", action="store_false")
    s.add_argument("--archive", type=Path, help="read .lean files from STEM.partNN")
    s.add_argument("--under", default="", help="archive folder that holds the project")
    s.set_defaults(run=cmd_statements)

    s = sub.add_parser("audit", help="every static check on a Lean project, one JSON report")
    s.add_argument("root", type=Path)
    s.add_argument("--module", action="append", help="statement modules (default: lib roots)")
    s.add_argument("--severity", choices=audit.SEVERITIES, default="medium")
    s.add_argument("--json", type=Path)
    s.add_argument("--archive", type=Path, help="read .lean files from STEM.partNN")
    s.add_argument("--under", default="", help="archive folder that holds the project")
    s.set_defaults(run=cmd_audit)

    s = sub.add_parser("imports", help="import graph and the cone of the statement modules")
    s.add_argument("root", type=Path)
    s.add_argument("--roots", nargs="+")
    s.add_argument("--hatches", type=Path, help="scan JSON to split by cone")
    s.add_argument("--json", type=Path)
    s.add_argument("--archive", type=Path, help="read .lean files from STEM.partNN")
    s.add_argument("--under", default="", help="archive folder that holds the project")
    s.set_defaults(run=cmd_imports)

    s = sub.add_parser("decls", help="declaration graph from source and its dominator tree")
    s.add_argument("root", type=Path)
    s.add_argument("--roots", nargs="+", help="modules whose declarations start the walk")
    s.add_argument("--min-share", type=float, default=0.01)
    s.add_argument("--depth", type=int, default=8)
    s.add_argument("--folder-depth", type=int, default=3)
    s.add_argument("--top", type=int, default=25)
    s.add_argument("--json", type=Path)
    s.add_argument("--svg", type=Path)
    s.add_argument("--start", nargs="+", help="declarations that start the walk instead")
    s.add_argument("--web", type=Path, help="dominator tree and references for the browser view")
    s.add_argument("--web-min-lines", type=int, default=1)
    s.add_argument("--archive", type=Path, help="read .lean files from STEM.partNN")
    s.add_argument("--under", default="", help="archive folder that holds the project")
    s.set_defaults(run=cmd_decls)

    s = sub.add_parser("forms", help="the statement library: RH and its equivalent forms")
    s.add_argument("--audit", type=Path, help="match the root theorems of an audit JSON report")
    s.add_argument("--out", type=Path, help="write the Markdown report here")
    s.set_defaults(run=cmd_forms)

    s = sub.add_parser("criteria", help="numerical checks of Robin, Lagarias, Li and Baez-Duarte")
    s.add_argument("--robin", type=int, default=100_000, help="check n up to this")
    s.add_argument("--li", type=int, default=20, help="Li coefficients up to this n")
    s.add_argument("--radius", type=float, default=0.8)
    s.add_argument("--points", type=int, default=512)
    s.add_argument("--baez-duarte", type=int, default=0, metavar="N", help="d_N^2 up to N")
    s.add_argument("--chart", type=Path, help="plot d_N^2 log N to this image")
    s.add_argument("--bcf-chart", type=Path, help="plot least squares against BCF")
    s.set_defaults(run=cmd_criteria)

    s = sub.add_parser("riesz", help="Riesz and Hardy-Littlewood functions against the zeros")
    s.add_argument("--xmax", type=float, default=1e9)
    s.add_argument("--points", type=int, default=120)
    s.add_argument("--kmax", type=float, default=2e7, help="largest n in the Moebius sums")
    s.add_argument("--zeros", type=int, default=30)
    s.add_argument("--chart", type=Path)
    s.set_defaults(run=cmd_riesz)

    s = sub.add_parser("colossal", help="Robin's inequality on colossally abundant numbers")
    s.add_argument("--limit", type=float, default=1e8, help="largest prime factor")
    s.add_argument("--chart", type=Path, help="plot the scaled margin to this image")
    s.set_defaults(run=cmd_colossal)

    s = sub.add_parser("debruijn", help="zeros of the de Bruijn-Newman family H_t")
    s.add_argument("--zeros", type=int, default=6, help="track this many zeros")
    s.add_argument("--sum", type=int, default=100, help="zeros in the velocity sum")
    s.add_argument("--t-min", type=float, default=-0.5)
    s.add_argument("--t-max", type=float, default=0.5)
    s.add_argument("--steps", type=int, default=21)
    s.add_argument("--chart", type=Path, help="plot the zero paths to this image")
    s.set_defaults(run=cmd_debruijn)

    s = sub.add_parser("li", help="Li coefficients from the contour, the zeros and intervals")
    s.add_argument("--n", type=int, default=20)
    s.add_argument("--zeros", type=int, default=100, help="zeros summed before the tail")
    s.add_argument("--radius", type=float, default=0.8)
    s.add_argument("--points", type=int, default=512)
    s.add_argument("--certify", action="store_true", help="interval enclosures")
    s.add_argument("--dps", type=int, default=30)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_li)

    s = sub.add_parser("bounds", help="Schoenfeld's and Buthe's prime bounds at every x")
    s.add_argument("--limit", type=float, default=1e8)
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_bounds)

    s = sub.add_parser("sharp", help="where explicit prime bounds really start to hold")
    s.add_argument("--limit", type=float, default=1e8)
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_sharp)

    s = sub.add_parser("nicolas", help="Nicolas's inequality at every primorial")
    s.add_argument("--limit", type=float, default=1e8)
    s.add_argument("--chart", type=Path)
    s.set_defaults(run=cmd_nicolas)

    s = sub.add_parser("turing", help="count the zeros to a height by Turing's method")
    s.add_argument("--height", type=float, default=1e4)
    s.add_argument("--every", type=float, default=1000, help="also certify near each multiple")
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_turing)

    s = sub.add_parser("explicit", help="explicit formulas for psi and psi1 from the zeros")
    s.add_argument("--height", type=float, default=1e4)
    s.add_argument("--xmax", type=float, default=1e6)
    s.add_argument("--points", type=int, default=3000)
    s.add_argument("--small", type=float, default=40, help="x range of the psi0 panel")
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_explicit)

    s = sub.add_parser("bias", help="Chebyshev's bias: pi(x) against li(x) and Skewes")
    s.add_argument("--height", type=float, default=1e4)
    s.add_argument("--xmax", type=float, default=1e10)
    s.add_argument("--points", type=int, default=60)
    s.add_argument("--width", type=float, default=1e-9, help="bracket width for every zero")
    s.add_argument("--span", type=float, default=0.05, help="half width of the window in log x")
    s.add_argument("--scan", type=float, default=1000.0, help="top of the log x scan")
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_bias)

    s = sub.add_parser("race", help="prime race mod 3 or 4 from the zeros of L(s, chi)")
    s.add_argument("--mod", type=int, choices=(3, 4), default=4)
    s.add_argument("--height", type=float, default=2000.0)
    s.add_argument("--limit", type=float, default=1e9)
    s.add_argument("--points", type=int, default=4000)
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--chart", type=Path)
    s.add_argument("--region-chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_race)

    s = sub.add_parser("multirace", help="four-way prime races mod 8 or 12 (Feuerverger-Martin)")
    s.add_argument("--mod", type=int, choices=sorted(multirace.MODULI), default=8)
    s.add_argument("--height", type=float, default=1000.0)
    s.add_argument("--limit", type=float, default=1e10)
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_multirace)

    s = sub.add_parser("inequity", help="delta(q;a,b) for every q, Fiorilli-Martin series")
    s.add_argument("--qmax", type=int, default=50)
    s.add_argument("--height", type=float, default=500.0)
    s.add_argument("--terms", type=int, default=4)
    s.add_argument("--small", type=float, default=0.1)
    s.add_argument("--stall", type=float, default=1e-3)
    s.add_argument("--top", type=int, default=15)
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_inequity)

    s = sub.add_parser("grh", help="GRH to a height for every primitive character mod q")
    s.add_argument("--qmin", type=int, default=3)
    s.add_argument("--qmax", type=int, default=100)
    s.add_argument("--height", type=float, default=1000.0)
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_grh)

    s = sub.add_parser("dh", help="Davenport-Heilbronn: Turing's method fails, zeros located")
    s.add_argument("--height", type=float, default=200.0)
    s.add_argument("--every", type=float, default=1.0)
    s.add_argument("--gap", type=float, default=0.01, help="distance kept from the line")
    s.add_argument("--size", type=float, default=0.02)
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_dh)

    s = sub.add_parser("classno", help="class number formula against reduced binary forms")
    s.add_argument("--max", type=int, default=100_000, help="largest |d|")
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--json", type=Path)
    s.add_argument("--chart", type=Path)
    s.set_defaults(run=cmd_classno)

    s = sub.add_parser("lehmer", help="Lehmer pairs and de Bruijn-Newman lower bounds")
    s.add_argument("--height", type=float, default=1e4)
    s.add_argument("--top", type=int, default=10)
    s.add_argument("--collide", type=int, nargs="*", default=[], help="pairs to flow, by k")
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_lehmer)

    s = sub.add_parser("realzeros", help="no real zeros of L(s, chi_d) in (0, 1), certified")
    s.add_argument("--max", type=int, default=100_000, help="largest |d|")
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_realzeros)

    s = sub.add_parser("lowzeros", help="low-lying zeros of L(s, chi_d) against Katz-Sarnak")
    s.add_argument("--min", type=int, default=1000, help="smallest |d|")
    s.add_argument("--max", type=int, default=100_000, help="largest |d|")
    s.add_argument("--xmax", type=float, default=lowzeros.XMAX)
    s.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    s.add_argument("--chart", type=Path)
    s.add_argument("--json", type=Path)
    s.set_defaults(run=cmd_lowzeros)

    s = sub.add_parser("pages", help="data files for the browser pages from --json outputs")
    s.add_argument("--race", type=Path, nargs="+", help="race --json outputs")
    s.add_argument("--inequity", type=Path)
    s.add_argument("--graph", type=Path, help="decls --web output")
    s.add_argument("--graph-source", help="URL prefix for links to the declarations")
    s.add_argument("--graph-label", help="what the graph covers, shown on the page")
    s.add_argument("--out", type=Path, default=Path("web/data"))
    s.set_defaults(run=cmd_pages)

    s = sub.add_parser("judge", help="run comparator on planted solutions and check verdicts")
    s.add_argument("cases", type=Path)
    s.add_argument("--root", type=Path, default=Path("challenges"))
    s.add_argument("--json", type=Path)
    s.add_argument("--comparator", default="lake env comparator", help="command, config appended")
    s.add_argument("--suite", action="append", help="run only these suites")
    s.add_argument("--nanoda", action="store_true", help="also check with the nanoda kernel")
    s.set_defaults(run=cmd_judge)

    args = p.parse_args(argv)
    return args.run(args)
