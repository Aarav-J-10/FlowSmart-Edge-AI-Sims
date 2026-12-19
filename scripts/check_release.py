"""Check all packaged files and local documentation links without network access."""
from pathlib import Path
import hashlib
import re
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


def main():
    errors = []
    manifest = ROOT / "SHA256SUMS"
    for entry in manifest.read_text(encoding="utf8").splitlines():
        wanted, name = entry.split("  ", 1)
        path = ROOT / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != wanted:
            errors.append(name)
        if path.suffix != ".md" or name.startswith("archive/"):
            continue
        for href in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf8")):
            if href.startswith(("http:", "https:", "#", "mailto:")):
                continue
            target = unquote(href.split("#")[0])
            if not (path.parent / target).exists():
                errors.append(f"{name} -> {target}")
    if errors:
        sys.exit("Mismatch or missing link\n" + "\n".join(errors))
    print("Release checksums and local Markdown links verified.")


if __name__ == "__main__":
    main()
