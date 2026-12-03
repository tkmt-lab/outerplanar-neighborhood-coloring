"""Exercise the appendix command lines against the same files and temporary variants."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def run(label, cwd, args, code, evidence):
    result = subprocess.run([sys.executable, "-B", *args], cwd=cwd,
                            text=True, capture_output=True)
    output = (result.stdout + result.stderr).strip()
    print(f"{label} | python3 -B {' '.join(map(str, args))} | exit={result.returncode}")
    print(output.splitlines()[-1] if output else "(no output)")
    if result.returncode != code or evidence not in output:
        raise ValueError(f"{label}: unexpected result\n{output}")


def expected_partition():
    def rows(name):
        with (HERE / "literature" / name).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream, delimiter="\t"))

    ids = {r["id"] for r in rows("population.tsv")}
    pins = {(r["source"], r["receipt"]) for r in rows("pdf-editions.tsv")}
    changes = {(r["id"], r["previous_version"]): r for r in rows("update.tsv")}
    read = set()
    for row in rows("original.tsv"):
        if row["cohort"] == "version":
            continue
        update = changes.get((row["id"], row["version"]))
        key = ("update", update["receipt"]) if update else ("original", row["receipt"])
        if key in pins:
            read.add(row["id"])
    unread = ids - read
    return (f"read ({len(read)}): {' '.join(sorted(read))}\n"
            f"unread ({len(unread)}): {' '.join(sorted(unread))}\n"
            f"intersection=0 duplicate IDs=0 union={len(ids)}/{len(ids)}")


def ledger_case(directory, label, file, ident, changes, code, evidence, **select):
    source = HERE / "literature" / file
    with source.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        rows = list(reader)
        fields = reader.fieldnames
    row, = [r for r in rows if r["id"] == ident and all(r[k] == v for k, v in select.items())]
    row.update(changes)
    dest = directory / "literature" / file
    with dest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    try:
        run(label, directory, ["recount.py"], code, evidence)
    finally:
        shutil.copyfile(source, dest)


def certificate_case(label, directory, code):
    table, dag = directory / "closure.json.gz", directory / "closure-dag.txt"
    print(f"{label} | shared gzip SHA256={hashlib.sha256(table.read_bytes()).hexdigest()}")
    run(label, HERE, ["check_delivery.py", directory, "controls"], code,
        "invalid row at 0" if code else "four-colour vertices")
    run(label, HERE, ["verify.py", table, dag], code,
        "invalid row at 0" if code else '"transition_profiles":')


def main():
    with tempfile.TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        shutil.copyfile(HERE / "recount.py", tmp / "recount.py")
        shutil.copytree(HERE / "literature", tmp / "literature")
        run("ledger", tmp, ["recount.py"], 0, expected_partition())
        unread = "W4387092093"
        ledger_case(tmp, "ledger-alias", "update.tsv", unread, {"body": "全文PDF"},
                    1, "successful PDF receipt required")
        ledger_case(tmp, "unknown status", "update.tsv", unread, {"body": "?"}, 1, "unknown body status")
        reviewed = "W4410216750"
        ledger_case(tmp, "alternate spelling with PDF", "update.tsv", reviewed,
                    {"body": "全文PDF"}, 0, expected_partition())
        ledger_case(tmp, "alternate spelling, wrong digest", "update.tsv", reviewed,
                    {"body": "全文PDF", "sha256": "0"*64}, 1, "ledger digest")
        ledger_case(tmp, "wrong edition", "update.tsv", reviewed, {"target_version": "v99"},
                    1, "edition or PDF digest")
        ledger_case(tmp, "original wrong edition", "original.tsv", "W4306856302",
                    {"version": "2203.01088v2", "body": "PDF"}, 1, "edition or PDF digest")
        ledger_case(tmp, "original wrong ID", "original.tsv", "W4306856302",
                    {"receipt": "ref1.pdf"}, 1, "receipt ID")
        ledger_case(tmp, "carried digest", "pdf-editions.tsv", "W4415848074",
                    {"sha256": "0"*64}, 1, "edition or PDF digest")

        source = HERE / "tables" / "open-um4"
        certificate_case("integer rows", source, 0)
        original = json.loads(gzip.decompress((source / "closure.json.gz").read_bytes()))
        first = original["representatives"][0]["rows"][0]
        if first != [1, 1, 0, 0] or any(type(x) is not int for x in first):
            raise ValueError("unexpected first row")
        shutil.copyfile(source / "closure-dag.txt", tmp / "closure-dag.txt")
        for col, number in enumerate(first.copy()):
            for flag in (True, False):
                first[col] = flag
                data = gzip.compress(json.dumps(original).encode(), mtime=0)
                (tmp / "closure.json.gz").write_bytes(data)
                certificate_case(f"column {col+1} = {json.dumps(flag)}", tmp, 1)
            first[col] = number


if __name__ == "__main__":
    main()
