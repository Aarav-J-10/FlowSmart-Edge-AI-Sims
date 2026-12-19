"""Inventory and optionally authenticate the imported files against the input ZIP."""
from pathlib import Path
from zipfile import ZipFile
from collections import defaultdict
import csv
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "archive"
OUT = ROOT / "evidence/sources"
OUT.mkdir(parents=True, exist_ok=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def kind(name):
    if name.endswith(".pdf"):
        return "original claim document"
    if "REJECTED" in name:
        return "rejected calibration"
    if name.endswith(".py"):
        return "historical code"
    if name.endswith(".xml"):
        return "network or sample traffic"
    if "raw_" in name:
        return "historical run data"
    if "tune" in name or "satflow" in name:
        return "historical search"
    if "template" in name:
        return "field form"
    if "summary" in name or name.endswith(".csv"):
        return "previous analysis"
    if name.endswith("reproduce.sh"):
        return "superseded entry point"
    return "documentation or metadata"


def inventory():
    seen = defaultdict(list)
    rows = []
    for f in sorted(SOURCE.rglob("*"), key=lambda p: p.as_posix()):
        if not f.is_file() or "__pycache__" in f.parts:
            continue
        key = f.relative_to(ROOT).as_posix()
        data = f.read_bytes()
        digest = sha(data)
        rows.append(dict(path=key, bytes=len(data), sha256=digest, role=kind(key),
                         same_content_as=next(iter(seen[digest]), "")))
        seen[digest].append(key)
    return rows


if __name__ == "__main__":
    rows = inventory()
    path = OUT / "inventory.csv"
    if "--check" in sys.argv:
        with path.open(encoding="utf8") as f:
            saved = list(csv.DictReader(f))
        if saved != [{k: str(v) for k, v in r.items()} for r in rows]:
            raise ValueError("The archived sources changed")
    else:
        with path.open("w", encoding="utf8", newline="") as f:
            handle = csv.DictWriter(f, fieldnames=rows[0])
            handle.writeheader()
            handle.writerows(rows)
    if "--zip" in sys.argv:
        original = Path(sys.argv[sys.argv.index("--zip") + 1])
        with ZipFile(original) as z:
            index = {x.filename: sha(z.read(x)) for x in z.infolist() if not x.is_dir()}
        if index != {r["path"][8:]: r["sha256"] for r in rows if r["path"].startswith("archive/flowsmart-sim/")}:
            raise ValueError("Input ZIP mismatch")
        print("Verified supplied ZIP", len(index), "files", sha(original.read_bytes()))
    print("Sources", len(rows), "duplicate files", sum(bool(r["same_content_as"]) for r in rows))
