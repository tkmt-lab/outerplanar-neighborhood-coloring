"""Package the wire JSON and the textual DAG for Lean. No mathematical checks."""
import argparse
import gzip
import json
from pathlib import Path


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def decimal(word):
    if not (word.isascii() and word.isdecimal()):
        raise ValueError(f"expected an unsigned decimal, got {word!r}")
    return int(word)


def convert(table, dag):
    with gzip.open(table, "rt", encoding="utf-8") as stream:
        data = json.load(stream, object_pairs_hook=unique_fields)
    nodes = []
    for line_no, line in enumerate(dag.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            ident, op, *args = line.split()
            nodes.append([op, *map(decimal, args), decimal(ident)])
        except ValueError as exc:
            raise ValueError(f"{dag}:{line_no}: {exc}") from exc
    return {"table": data, "dag": nodes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("table", "dag", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    packed = convert(args.table, args.dag)
    args.output.write_text(json.dumps(packed, ensure_ascii=False, allow_nan=False,
                                      separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
