# Verify the distribution

Run each block in order in the same POSIX shell, starting in the directory containing this file. Use a clean unpacked copy. The inventory covers every regular file below this directory except the inventory itself. The check reports missing, extra, duplicate and mismatched entries. Only the explicit `create` command writes an inventory.

For byte comparisons use Linux, Python 3.12.14 (standard library, zlib 1.3.2), pdfTeX 1.40.26 (TeX Live 2025/dev/Debian), Latin Modern, AMS, booktabs, geometry and hyperref. Install Lean 4.35.0 with its Lake on PATH. The commands also use mktemp, cmp, sha256sum and cp. The checks read the included data offline.

```sh
python3 -B verify_manifest.py check
work=$(mktemp -d)
python3 -B rebuild.py "$work/rebuilt"
python3 -B "$work/rebuilt/verify_manifest.py" create
python3 -B "$work/rebuilt/verify_manifest.py" check
```

The builder copies the sources into an empty destination. It runs pdfLaTeX twice with `SOURCE_DATE_EPOCH=1795910400` and shell escape disabled. It calculates all three certificates from the two seeds and derives the Lean input from the four-color certificate. The comparison table in `checks/controls` is a fixed negative control. All gzip streams use level 9, no filename and mtime 0. The four-color stream uses OS byte 255 and includes a final newline in its JSON. The two three-color streams use OS byte 3 and omit the final newline.

```sh
cmp paper/paper.pdf "$work/rebuilt/paper/paper.pdf"
cmp checks/tables/open-um4/closure.json.gz "$work/rebuilt/checks/tables/open-um4/closure.json.gz"
cmp checks/tables/open-um4/closure-dag.txt "$work/rebuilt/checks/tables/open-um4/closure-dag.txt"
cmp checks/tables/open-cf3/closure.json.gz "$work/rebuilt/checks/tables/open-cf3/closure.json.gz"
cmp checks/tables/open-cf3/closure-dag.txt "$work/rebuilt/checks/tables/open-cf3/closure-dag.txt"
cmp checks/tables/closed-um3/closure.json.gz "$work/rebuilt/checks/tables/closed-um3/closure.json.gz"
cmp checks/tables/closed-um3/closure-dag.txt "$work/rebuilt/checks/tables/closed-um3/closure-dag.txt"
cmp checks/candidate.json "$work/rebuilt/checks/candidate.json"
cmp MANIFEST.json "$work/rebuilt/MANIFEST.json"
```

Replay the finite certificates and the literature count on the regenerated data. The three table checks cover 201, 308 and 9,218 seed or composition cases respectively. The literature count gives 63 works, 54 with full text and 9 with limited coverage. Lake writes its build cache into a separate copy.

```sh
(cd "$work/rebuilt/checks" && sha256sum -c SHA256SUMS)
(cd "$work/rebuilt/checks" && python3 -B check_delivery.py tables/open-um4 controls)
(cd "$work/rebuilt/checks" && python3 -B verify.py tables/open-um4/closure.json.gz tables/open-um4/closure-dag.txt)
(cd "$work/rebuilt/checks" && python3 -B verify.py tables/open-cf3/closure.json.gz tables/open-cf3/closure-dag.txt --mode open-cf --k 3 --grammar outer)
(cd "$work/rebuilt/checks" && python3 -B verify.py tables/closed-um3/closure.json.gz tables/closed-um3/closure-dag.txt --mode closed-um --k 3 --grammar outer)
(cd "$work/rebuilt/checks" && python3 -B recount.py)
cp -R "$work/rebuilt/checks" "$work/lean"
(cd "$work/lean" && LEAN_NUM_THREADS=1 lake build)
```
