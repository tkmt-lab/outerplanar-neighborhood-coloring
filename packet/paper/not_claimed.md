# Scope of the three neighborhood coloring bounds

All graphs are finite, simple and undirected. Every vertex receives a color, and adjacent vertices may have the same color. A value is the least palette size sufficient for every graph of the specified family. Open CF asks for a color occurring once among the neighbors. Open UM asks for the largest neighbor color to occur once. Closed UM tests the neighbors together with the vertex itself.

| Item | Condition | Family | Sharp value |
|---|---|---|---:|
| (e) | open CF | Outerplanar without isolated vertices | 3 |
| (f) | open UM | Outerplanar without isolated vertices and, separately, all graphs of treewidth at most two without isolated vertices | 4 |
| (g) | closed UM | Outerplanar including isolated vertices | 3 |

All lower bounds are known. In the FLRS author manuscript v2, Theorem 1.2(a) gives the open CF lower bound, Proposition 4.2 gives the open UM lower bound, and Theorem 1.2(d) gives the closed UM lower bound. A triangle, the 11-vertex graph of Appendix B, and a four-cycle witness the respective bounds. The 11-vertex graph has 16 edges after deleting (1,3) and (7,9) from the labeled 18-edge precursor. The reduced graph admits no three-color open UM coloring among 177,147 assignments. Its comparison with the precursor uses their edge lists. No isomorphism with FLRS Figure 5 is asserted.

## Literature coverage

As of 29 November 2026 the OpenAlex list of works citing FLRS (W4300861154) contained 63 works. Full texts were screened for 54. For the remaining 9, evidence extended to abstracts (7) or bibliographic records and excerpts (2). The FLRS theorem numbers refer to arXiv:2202.02570v2. The journal text in Discrete Applied Mathematics 324 (2023), 80–92, was unread. Within this search we found no earlier general upper bound of three for outerplanar open CF, four for outerplanar open UM, or four for open UM at treewidth at most two. Priority remains undetermined. The closed UM upper bound is a corollary of the width-two step in the proof of Sedlar–Škrekovski Lemma 4 and the extension in Lemma 5 (arXiv:2611.23478v1). The finite table gives another proof.

## Proof and formalization

Two designs and three implementations support the upper bounds. The two implementations using a guessed witnessing color yield identical sets of relations in all three modes (open CF, open UM, closed UM). The graph coverage, replacement lemma and induction from finite tables to arbitrary graphs are proofs on paper. The main graph theorem has statement-level (L1) scope in Lean. Lean 4.35.0 checks the fixed four-color open UM table for (f) and small examples. In Certificate.lean, small_checked and fixed_packet_checked both use native_decide, so native evaluation is trusted. The open CF and closed UM tables are checked outside Lean.

## Exclusions

- Priority for (e), (f), or the treewidth extension, or a complete literature search.
- A new lower bound, an original closed UM upper bound, or an isomorphism with the FLRS drawing.
- A result for Conjecture 9.1(c), the coloring numbers of planar graphs in general, or a proper-coloring bound.
- A Lean proof of the general graph theorem, a Lean check of the other two mode tables, or three different certificate designs.
