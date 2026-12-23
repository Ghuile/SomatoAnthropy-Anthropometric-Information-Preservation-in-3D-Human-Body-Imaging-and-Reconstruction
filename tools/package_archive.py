"""Recreate the software archive from the repository or clean source ZIP."""
import argparse
import hashlib
import json
import stat
import zipfile
from pathlib import Path


def build(root, target):
    root = Path(root).resolve()
    names = json.loads((root / "tools/distribution.json").read_bytes())
    if sorted(set(names)) != names or len({n.casefold() for n in names}) != len(names):
        raise ValueError("Unsorted or duplicate names")
    data = {}
    for name in names:
        src = root / name
        if (not src.is_file() or src.resolve() != src or not src.is_relative_to(root)
                or src.relative_to(root).as_posix() != name or ".." in name.split("/")
                or "\\" in name or ":" in name or name == "MANIFEST.sha256"):
            raise ValueError("Invalid source member")
        data[name] = src.read_bytes()
    data["MANIFEST.sha256"] = "".join(
        f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n, b in data.items()
    ).encode()
    with zipfile.ZipFile(target, "x") as bundle:
        for name, payload in sorted(data.items()):
            entry = zipfile.ZipInfo(name, (2026, 12, 23, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            bundle.writestr(entry, payload, zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(target) as bundle:
        if bundle.namelist() != sorted(data) or any(bundle.read(n) != v for n, v in data.items()):
            raise ValueError("Archive readback failed")
    print(hashlib.sha256(target.read_bytes()).hexdigest(), len(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_zip", type=Path)
    build(Path(__file__).resolve().parents[1], parser.parse_args().new_zip)
