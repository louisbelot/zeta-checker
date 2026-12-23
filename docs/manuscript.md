# Manuscript triage

`manuscript` works on the page-numbered text from `pdftext`. It indexes numbered
results (`Theorem 7.2.1.4 (Title).`, nested parentheses in titles included) with
their pages, and builds a cross-reference graph by assigning each mention of a
numbered result to the result whose header precedes it. Mentions inside citation
brackets don't count, so `[AB, Lemma 1]` is not a reference to Lemma 1.
A line holding only `Theorem 3.1.2.4.` at the left margin is a sentence that wrapped,
not a header; the parser skips it.

It then reports references to numbers that have no header, numbers used by two
headers, gaps in each numbering sequence (and whether the missing number is an
equation label such as `(3.1.2.5)`, since equations share the counter), editorial
markers (`??` from unresolved LaTeX references, TODO, "to be written", omitted
proofs) with page and line, and every bracket citation matched against the
bibliography.

With `--main 1.1` it also prints the shape of the reference graph: strongly connected
components with more than one result (Tarjan's algorithm, iterative so a long chain
can't overflow the stack), references to a result stated later in the text, the cone
of the main result (everything it reaches) and the longest chain under it, counted on
the condensation so a cycle counts once. A cycle in mention order is a fact about the
text, not about the logic: "see Remark 4" inside Theorem 3 and "by Theorem 3" inside
Remark 4 form one.

`tex` does the same from LaTeX source, which arXiv usually has and which removes the
guessing a PDF needs. It splices `\input` and `\include` (refusing paths outside the
source folder and input cycles), drops comments, `\iffalse` blocks and `comment`
environments while keeping line numbers, and reads `\newtheorem` and `\declaretheorem`
declarations to number every theorem-like environment the way LaTeX would: shared
counters, counters reset per section or chapter, starred environments unnumbered,
letters after `\appendix`. Edges come from `\ref`, `\cref`, `\autoref` and friends; a
`proof` belongs to the last result before it that needs one, or to the result its
optional argument references (`\begin{proof}[Proof of Theorem~\ref{thm:main}]`). It
lists results with no proof environment (and whether their statement cites a source),
references to labels that don't exist, labels defined twice, `\todo` notes, comments
that say TODO, FIXME or "gap", and citation keys missing from the `.bib` or `.bbl`.

```
$ zeta-checker tex tests/fixtures/tex/paper/main.tex --main thm:main
...
results with no proof environment: 3
where                result     cites  label
sections/defs.tex:4  Claim             sections/defs.tex:4
main.tex:33          Lemma 2.3  yes    lem:weil
main.tex:36          Lemma 2.4         lem:open
...
cycles among results: 1
  Lemma 2.1 -> Lemma 2.2
references to a result stated later: 3
  Theorem 1.1 -> Lemma 2.1
  Theorem 1.1 -> Proposition A.1
  Lemma 2.1 -> Lemma 2.2
cone of Theorem 1.1: 4 of 10 results, longest chain 1
```

---

[All write-ups](README.md) · Next: [Equivalent forms of RH](forms.md)
