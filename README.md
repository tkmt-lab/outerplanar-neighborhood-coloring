# Sharp neighborhood coloring bounds for outerplanar graphs

**Tatsuhiko Takimoto**

Version 1.0.0 — 2026-12-04. DOI: —.

A coloring is conflict-free (CF) on a neighborhood if some color occurs exactly once in it, and unique-maximum (UM) if its largest color occurs exactly once. Every vertex receives a color, and adjacent vertices may share one. The open neighborhood consists of the neighbors; the closed neighborhood includes the vertex itself. The [paper](packet/paper/paper.pdf) ([LaTeX source](packet/paper/paper.tex)) determines the least palette size sufficient for every graph of each family below. All graphs are finite, simple and undirected. FLRS denotes Fabrici, Lužar, Rindošová and Soták.

1. Three is the least number of colors sufficient for conflict-free coloring of open neighborhoods in every outerplanar graph without isolated vertices (e). The lower bound is due to FLRS, Theorem 1.2(a); a triangle witnesses it.
2. Four is the least number of colors sufficient for unique-maximum coloring of open neighborhoods in every outerplanar graph without isolated vertices (f). FLRS Proposition 4.2 gives an outerplanar graph requiring four colors.
3. Four is the least number of colors sufficient for unique-maximum coloring of open neighborhoods in every graph of treewidth at most two without isolated vertices (f). The outerplanar example of FLRS Proposition 4.2 belongs to this family and gives the same lower bound.
4. Three is the least number of colors sufficient for unique-maximum coloring of closed neighborhoods in every outerplanar graph, including graphs with isolated vertices (g). The upper bound follows from the proof of Sedlar and Škrekovski's Lemma 4 together with Lemma 5; the paper gives another proof. FLRS Theorem 1.2(d) gives the lower bound.

The labels (e), (f) and (g) refer to Conjecture 9.1 of FLRS. All lower bounds are previously known. Two certificate designs and three implementations support the upper bounds. Lean 4.35.0 uses `native_decide` for the fixed four-color table for (f) and small examples. The coverage of arbitrary graphs by the constructions and the induction that replaces pieces by representatives are proved on paper. Python checks the other two tables.

On 29 November 2026 the OpenAlex list of works citing FLRS contained 63 works. We screened 54 full texts, seven abstracts and two bibliographic records or excerpts, and consulted the FLRS author manuscript v2; the journal text remained unread. Within this search we found no earlier general upper bounds for (e), (f) or the treewidth extension. See [`packet/README.md`](packet/README.md) and the [literature records](packet/checks/literature/).

Not claimed: Conjecture 9.1(c) and the values for planar graphs in general remain outside the scope of the paper. We make no claim of priority. The full list of exclusions is in [`packet/paper/not_claimed.md`](packet/paper/not_claimed.md).

## Contents

- [`packet/`](packet/): the distributed packet, unchanged: the [paper](packet/paper/) with its LaTeX source, [scope note](packet/paper/README.md), [claim statements](packet/paper/claims.json) and [exclusions](packet/paper/not_claimed.md); the [certificates, checkers, Lean sources and proof](packet/checks/README.md) ([proof](packet/checks/PROOF.md)); the [literature records](packet/checks/literature/); the [claims](packet/claims.json); the builder [`rebuild.py`](packet/rebuild.py); the [reproduction instructions](packet/VERIFY.md); and a [Japanese README](packet/README.ja.md).

## Reproduce

The commands are in [`packet/VERIFY.md`](packet/VERIFY.md). Run them in order in the same POSIX shell from `packet/`:

```sh
python3 -B verify_manifest.py check
work=$(mktemp -d)
python3 -B rebuild.py "$work/rebuilt"
python3 -B "$work/rebuilt/verify_manifest.py" create
python3 -B "$work/rebuilt/verify_manifest.py" check
cmp paper/paper.pdf "$work/rebuilt/paper/paper.pdf"
cmp checks/tables/open-um4/closure.json.gz "$work/rebuilt/checks/tables/open-um4/closure.json.gz"
cmp checks/tables/open-um4/closure-dag.txt "$work/rebuilt/checks/tables/open-um4/closure-dag.txt"
cmp checks/tables/open-cf3/closure.json.gz "$work/rebuilt/checks/tables/open-cf3/closure.json.gz"
cmp checks/tables/open-cf3/closure-dag.txt "$work/rebuilt/checks/tables/open-cf3/closure-dag.txt"
cmp checks/tables/closed-um3/closure.json.gz "$work/rebuilt/checks/tables/closed-um3/closure.json.gz"
cmp checks/tables/closed-um3/closure-dag.txt "$work/rebuilt/checks/tables/closed-um3/closure-dag.txt"
cmp checks/candidate.json "$work/rebuilt/checks/candidate.json"
cmp MANIFEST.json "$work/rebuilt/MANIFEST.json"
(cd "$work/rebuilt/checks" && sha256sum -c SHA256SUMS)
(cd "$work/rebuilt/checks" && python3 -B check_delivery.py tables/open-um4 controls)
(cd "$work/rebuilt/checks" && python3 -B verify.py tables/open-um4/closure.json.gz tables/open-um4/closure-dag.txt)
(cd "$work/rebuilt/checks" && python3 -B verify.py tables/open-cf3/closure.json.gz tables/open-cf3/closure-dag.txt --mode open-cf --k 3 --grammar outer)
(cd "$work/rebuilt/checks" && python3 -B verify.py tables/closed-um3/closure.json.gz tables/closed-um3/closure-dag.txt --mode closed-um --k 3 --grammar outer)
(cd "$work/rebuilt/checks" && python3 -B recount.py)
cp -R "$work/rebuilt/checks" "$work/lean"
(cd "$work/lean" && LEAN_NUM_THREADS=1 lake build)
```

The first command prints `Verified 53 files.`; `packet/README.md` says 52 because it was written before `claims.json` was added at the packet root.

They check every packet file against `packet/MANIFEST.json`, rebuild the paper and the three certificate tables from source and compare them byte for byte, replay the finite certificates and the literature count on the regenerated data, and build the Lean sources. VERIFY.md gives the versions for byte comparison: Linux, Python 3.12.14 (standard library, zlib 1.3.2), pdfTeX 1.40.26 (TeX Live 2025/dev/Debian) with Latin Modern, AMS, booktabs, geometry and hyperref, and Lean 4.35.0 with its Lake.

[`.github/workflows/verify.yml`](.github/workflows/verify.yml) runs these commands in one job in a Debian 13 container, which provides pdfTeX 1.40.26, with CPython 3.12.14 installed by uv and Lean 4.35.0 installed by elan from `packet/checks/lean-toolchain`. It then checks that the checkout is still clean.

## Authorship and AI assistance

Tatsuhiko Takimoto takes responsibility for the text and its mathematical claims. AI tools, including OpenAI Codex, assisted with manuscript preparation and numerical checks (see “Use of AI” in the paper).

## License

Code and CI: Apache-2.0. Article, original text and data: CC BY 4.0. See [LICENSE](LICENSE), [packet/LICENSE](packet/LICENSE) and the full license texts [Apache-2.0.txt](Apache-2.0.txt), [CC-BY-4.0.txt](CC-BY-4.0.txt). The Latin Modern fonts embedded in the PDF keep the GUST Font License ([packet/licenses/GUST-FONT-LICENSE.txt](packet/licenses/GUST-FONT-LICENSE.txt)). Third-party bibliographic metadata in the literature records retains its original rights. Cited third-party publications are not redistributed.
