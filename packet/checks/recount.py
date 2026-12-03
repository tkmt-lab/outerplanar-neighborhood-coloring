"""Reconcile the two edition ledgers and partition the frozen OpenAlex cohort."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parent / "literature"
FULL = {"PDF", "全文PDF"}
OTHER = {"未取得", "撤回告知", "本文未取得（書誌）", "本文未取得（前回までの到達点を含め抄録）", "掲載抄録・書誌まで"}


def tsv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def index(rows, *fields):
    result = {}
    for row in rows:
        parts = tuple(row[f] for f in fields)
        key = parts[0] if len(parts) == 1 else parts
        require(all(parts) and key not in result, f"empty or duplicate key {key}")
        result[key] = row
    return result


def routes(name):
    lines = (DATA / name).read_text(encoding="utf-8").splitlines()
    return index(map(json.loads, lines), "key")


def inspect(row, rec, editions, source, pdf_dir):
    ident, body, key = row["id"], row["body"], row["receipt"]
    delta = source == "update"
    version = row["target_version" if delta else "version"]
    label = f"{ident} [{version}] receipt={key}"
    require(body in FULL | OTHER, f"{label}: unknown body status {body!r}")
    require(ident in rec["ids" if delta else "items"], f"{label}: receipt ID")
    url = rec.get("final", rec["url"]) if delta else rec["url"]
    require(url == row["url"], f"{label}: receipt URL")
    if body not in FULL:
        return False
    pdf = rec.get("pdf") is True if delta else rec.get("pages", 0) > 0
    require(rec.get("http") == 200 and pdf and rec.get("bytes", 0) > 0,
            f"{label}: successful PDF receipt required")
    pin = editions.get((source, ident, version))
    digest = rec.get("sha256", "")
    require(pin is not None and pin["receipt"] == key and pin["sha256"] == digest
            and re.fullmatch("[0-9a-f]{64}", digest), f"{label}: edition or PDF digest")
    if delta:
        require(row["sha256"] == digest, f"{label}: ledger digest")
        if pdf_dir:
            data = (pdf_dir / (key + ".body")).read_bytes()
            require(data.startswith(b"%PDF-") and hashlib.sha256(data).hexdigest() == digest,
                    f"{label}: PDF bytes")
    return True


def recount(pdf_dir=None):
    original = index(tsv("original.tsv"), "id", "version")
    updates = index(tsv("update.tsv"), "id", "previous_version")
    population = index(tsv("population.tsv"), "id")
    editions = index(tsv("pdf-editions.tsv"), "source", "id", "version")
    old_routes, new_routes = routes("original-routes.jsonl"), routes("update-routes.jsonl")
    citations = index((r for r in original.values() if r["cohort"] in {"old16", "old47"}), "id")
    require(population.keys() == citations.keys(), "original citation IDs differ from OpenAlex cohort")
    for key, row in citations.items():
        require(row["cohort"] == population[key]["cohort"], f"cohort mismatch {key}")
    require(all(r["cohort"] in {"old16", "old47", "version"} for r in original.values()),
            "unknown original cohort")
    carried = "W4415848074"
    target = {k for k, r in original.items() if r["cohort"] == "old16" and r["id"] != carried}
    version_keys = {k for k, r in original.items() if r["receipt"] in {"fl.pdf", "pubFL", "ref60.pdf"}}
    require(updates.keys() == target | version_keys, "missing or extra update editions")
    status = {}
    for key, row in original.items():
        status[key] = inspect(row, old_routes[row["receipt"]], editions, "original", None)
    require(status[carried, citations[carried]["version"]], "missing carried PDF")
    for key, row in updates.items():
        require(row["cohort"] == ("old15" if key in target else "version")
                and row["doi"] == original[key]["doi"], f"update identity {key}")
        status[key] = inspect(row, new_routes[row["receipt"]], editions, "update", pdf_dir)

    for old, new in [("fl.pdf", "flpdf"), ("ref60.pdf", "ss-v1")]:
        require(old_routes[old]["sha256"] == new_routes[new]["sha256"], f"version mismatch {new}")
    require(new_routes["sspdf"]["sha256"] == new_routes["ss-v1"]["sha256"], "S–Š version mismatch")
    search = json.loads((DATA / "coauthor-query.json").read_text())
    require(index(search["results"], "id").keys() == index(new_routes["ss-compare"]["results"], "id").keys(),
            "coauthor query editions differ")

    ids = set(population)
    read = {r["id"] for r in citations.values() if status[r["id"], r["version"]]}
    unread = ids - read
    require(not (read & unread) and read | unread == ids, "incomplete partition")
    print(f"read ({len(read)}):", " ".join(sorted(read)))
    print(f"unread ({len(unread)}):", " ".join(sorted(unread)))
    print(f"intersection={len(read & unread)} duplicate IDs={len(population)-len(ids)} "
          f"union={len(read | unread)}/{len(ids)}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pdf-dir", type=Path, help="also verify <receipt>.body for follow-up PDFs")
    try:
        recount(cli.parse_args().pdf_dir)
    except (KeyError, ValueError, OSError) as exc:
        cli.exit(1, f"REJECT: {exc}\n")
