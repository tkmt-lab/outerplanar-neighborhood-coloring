"""Create or check the SHA-256 inventory of the directory containing this script."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST.json"


def inventory():
    records = {}
    for folder, directories, names in os.walk(ROOT, onerror=raise_error):
        for name in directories + names:
            path = Path(folder) / name
            if path.is_symlink():
                raise ValueError(f"unexpected symbolic link: {path.relative_to(ROOT)}")
        for name in names:
            path = Path(folder) / name
            if not path.is_file():
                raise ValueError(f"expected a regular file: {path}")
            if path == MANIFEST:
                continue
            data = path.read_bytes()
            key = path.relative_to(ROOT).as_posix()
            records[key] = dict(path=key, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return records


def raise_error(error):
    raise error


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def create(actual):
    payload = {"files": [actual[key] for key in sorted(actual)]}
    data = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode()
    with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            temporary.chmod(0o644)
            temporary.replace(MANIFEST)
        finally:
            temporary.unlink(missing_ok=True)


def check(actual):
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(payload, dict) or set(payload) != {"files"} or not isinstance(payload["files"], list):
        raise ValueError("expected an object with a files array")
    expected = {}
    for row in payload["files"]:
        if not isinstance(row, dict) or set(row) != {"path", "bytes", "sha256"}:
            raise ValueError(f"invalid file entry: {row!r}")
        key = row["path"]
        if not isinstance(key, str) or type(row["bytes"]) is not int or row["bytes"] < 0:
            raise ValueError(f"invalid path or size: {row!r}")
        if not isinstance(row["sha256"], str) or not re.fullmatch("[0-9a-f]{64}", row["sha256"]):
            raise ValueError(f"invalid SHA-256: {key}")
        if key in expected:
            raise ValueError(f"duplicate path: {key}")
        expected[key] = row
    errors = []
    for key in sorted(expected.keys() | actual.keys()):
        if key not in actual:
            errors.append(f"missing: {key}")
        elif key not in expected:
            errors.append(f"extra: {key}")
        elif expected[key] != actual[key]:
            errors.append(f"size or SHA-256 mismatch: {key}")
    if errors:
        raise ValueError("\n".join(errors))
    print(f"Verified {len(actual)} files.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("check", "create"))
    args = cli.parse_args()
    try:
        (check if args.action == "check" else create)(inventory())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
