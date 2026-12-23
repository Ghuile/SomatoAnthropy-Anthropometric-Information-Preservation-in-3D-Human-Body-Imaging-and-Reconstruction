"""Authentication precedes CSV parsing. Refuse all unexpected paths and archive versions."""

import hashlib
import io
import json
import os
import stat
import unicodedata
import zipfile
from importlib.resources import files
from pathlib import Path

from . import reference


def require(condition):
    if not condition:
        raise ValueError("unrecognised or modified release")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def safe(names):
    unique = set()
    for name in names:
        require(
            name and unicodedata.normalize("NFC", name) == name and name.casefold() not in unique
        )
        unique.add(name.casefold())
        for part in name.split("/"):
            require(
                part not in ("", ".", "..")
                and part == part.strip()
                and not part.endswith(".")
                and not any(x in part for x in "\\:\0")
            )
            require(
                part.split(".")[0].upper()
                not in {
                    "AUX",
                    "CON",
                    "PRN",
                    "NUL",
                    *[f"{k}{n}" for k in ("COM", "LPT") for n in range(10)],
                }
            )
    return unique


def plain(p):
    st = p.lstat()
    return not p.is_symlink() and not getattr(st, "st_file_attributes", 0) & 0x400


def authenticated(path):
    """Match the 0.3.0 or 0.3.1 release against separate exact inventories."""
    for version, name in (("0.3.0", "binding.json"), ("0.3.1", "binding031.json")):
        spec = json.loads(files(__package__).joinpath(name).read_bytes())
        require(spec["version"] == version and spec["archive"] == "SomatoAnthropy_Aggregates.zip")
        try:
            data = _authenticated(path, spec)
        except ValueError:
            continue
        require(json.loads(data["schema.json"])["version"] == version)
        return data
    raise ValueError("unrecognised or modified release")


def _authenticated(path, spec):
    parts = spec["members"]
    safe(parts)
    requested = Path(path)
    # Normalise the caller’s sibling path, but never archive member names.
    root = Path(os.path.abspath(requested))
    require(plain(root) and root.resolve() == root)
    require(all(plain(parent) for parent in root.parents))
    data = {}
    if root.is_dir():
        expected_dirs = {
            str(x).replace("\\", "/") for key in parts for x in Path(key).parents if str(x) != "."
        }

        def visit(p):
            for node in p.iterdir():
                name = node.relative_to(root).as_posix()
                require(plain(node))
                if node.is_dir():
                    require(name in expected_dirs)
                    visit(node)
                else:
                    require(
                        node.is_file()
                        and name in parts
                        and node.stat().st_size == parts[name]["bytes"]
                    )
                    data[name] = node.read_bytes()

        visit(root)
    else:
        require(
            root.is_file() and root.name == spec["archive"] and root.stat().st_size == spec["bytes"]
        )
        raw = root.read_bytes()
        require(sha(raw) == spec["sha256"])
        with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
            infos = bundle.infolist()
            safe(x.orig_filename for x in infos)
            require({x.filename for x in infos} == set(parts))
            for x in infos:
                require(
                    x.filename == x.orig_filename
                    and not x.is_dir()
                    and not x.flag_bits & 1
                    and x.compress_type in (0, 8)
                )
                require(
                    stat.S_IFMT(x.external_attr >> 16) in (0, stat.S_IFREG)
                    and not x.external_attr & 0x400
                )
                require(x.file_size == parts[x.filename]["bytes"])
                data[x.filename] = bundle.read(x)
    require(set(data) == set(parts))
    for name, b in data.items():
        require(sha(b) == parts[name]["sha256"] and len(b) == parts[name]["bytes"])
    return data


def read(path, action, key=None):
    data = authenticated(path)
    if action == "check":
        return reference.validate(data)
    if action == "lineage":
        return reference.Dataset(data).lineage(key)
    if action == "claim":
        return reference.Dataset(data).claim(key)
    if action == "result":
        return reference.result(data, key)
    if action == "display":
        return reference.display(data, key)
    raise ValueError("unknown action")
