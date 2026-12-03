# Sharp neighborhood coloring bounds for outerplanar graphs

Tatsuhiko Takimoto · Version 1.0.0 · [日本語](README.ja.md)

For outerplanar graphs without isolated vertices, three colors suffice for conflict-free coloring of open neighborhoods (e), and four suffice for unique-maximum coloring of open neighborhoods (f). The four-color bound extends to every graph of treewidth at most two without isolated vertices. Every vertex receives a color and adjacent vertices may share one. The known lower bounds make these palette sizes sharp.

From the root of your clone, run the following to verify the checked-out commit. It saves `packet.tar` and unpacks it in a new directory beside the clone.

```sh
commit=$(git rev-parse --verify 'HEAD^{commit}') &&
work=$(mktemp -d ../packet-check.XXXXXXXX) &&
git archive --format=tar --output="$work/packet.tar" "$commit" &&
mkdir "$work/files" &&
tar -xf "$work/packet.tar" -C "$work/files" &&
(cd "$work/files" && python3 -B verify_manifest.py check)
```

If you already have the distribution archive, start in the directory containing `packet.tar` and unpack it into an empty directory. Run the check from the extracted directory containing `MANIFEST.json`.

```sh
unpacked=$(mktemp -d ./packet-check.XXXXXXXX) &&
tar -xf packet.tar -C "$unpacked" &&
(cd "$unpacked" && python3 -B verify_manifest.py check)
```

Both checks read the supplied inventory and print `Verified 52 files.` on success.

See the [paper (PDF)](paper/paper.pdf), [proof and certificates](checks/README.md), [claim statements](paper/claims.json) and [reproduction instructions](VERIFY.md).

## Scope and prior work

Conflict-free means that some color occurs exactly once among a vertex's neighbors. Unique-maximum means that the largest color occurs exactly once. For closed neighborhoods, which include the vertex itself, the three-color bound (g) for outerplanar graphs follows from the proof of Sedlar and Škrekovski's Lemma 4 together with Lemma 5. The paper gives another proof. All lower bounds are previously known. Conjecture 9.1(c) and the values for planar graphs in general remain outside the scope of the paper.

On 29 November 2026 the OpenAlex list of works citing Fabrici, Lužar, Rindošová and Soták (FLRS) contained 63 works. We screened 54 full texts, seven abstracts and two bibliographic records or excerpts. We consulted the FLRS author manuscript v2. The journal text remained unread. Within this search we found no earlier general upper bounds for (e), (f) or the treewidth extension. We make no claim of priority. [Literature records](checks/literature/remaining-editions.tsv)

## What the checks establish

Two certificate designs and three implementations support the upper bounds. Lean 4.35.0 uses `native_decide` for the fixed four-color table for (f) and small examples. The coverage of arbitrary graphs by the constructions and the induction that replaces pieces by representatives are proved on paper. Python checks the other two tables. [Proof](checks/PROOF.md)

Reproduction uses Python 3, pdfLaTeX with Latin Modern and AMS packages, and Lake from Lean 4.35.0. The [verification instructions](VERIFY.md) give the versions for byte comparison. The author used AI assistance, including OpenAI Codex, for manuscript preparation and numerical checks, and takes responsibility for the text and mathematical claims.
