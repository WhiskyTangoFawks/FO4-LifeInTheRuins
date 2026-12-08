"""Writes build.json: each archive beside this script is rebuilt holding only the paths that the next-gen game's archives also hold.

Usage: python write_build.py NEXT_GEN_DATA_FOLDER
"""

import json
import logging
import struct
import sys
from pathlib import Path

HEADER = struct.Struct("<4sI4sIQ")
NAME_LENGTH = struct.Struct("<H")
NAME_ENCODING = "cp1252"
ARCHIVE_GLOB = "*.ba2"
SOURCE = Path(__file__).resolve().parent
LOGGER = logging.getLogger(__name__)


def archive_paths(archive: Path) -> list[str]:
    """Each path an archive holds, in its order, with `/` between segments."""
    with archive.open("rb") as file:
        _magic, _version, _kind, count, name_table = HEADER.unpack(file.read(HEADER.size))
        file.seek(name_table)
        paths = []
        for _ in range(count):
            (length,) = NAME_LENGTH.unpack(file.read(NAME_LENGTH.size))
            paths.append(file.read(length).decode(NAME_ENCODING).replace("\\", "/"))
    return paths


def build(next_gen_data: Path) -> dict[str, object]:
    next_gen = {path.lower() for archive in next_gen_data.glob(ARCHIVE_GLOB) for path in archive_paths(archive)}
    if not next_gen:
        raise FileNotFoundError(f"no archive in {next_gen_data}")
    kept: dict[str, list[str]] = {}
    for archive in sorted(SOURCE.glob(ARCHIVE_GLOB)):
        paths = archive_paths(archive)
        kept[archive.name] = [path for path in paths if path.lower() in next_gen]
        for path in paths:
            if path.lower() not in next_gen:
                LOGGER.info("%s: drops %s", archive.name, path)
    return {"version": 1, "steps": [{"unpack": kept}, {"pack": kept}]}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    (next_gen_data,) = sys.argv[1:]
    (SOURCE / "build.json").write_text(json.dumps(build(Path(next_gen_data))) + "\n")


if __name__ == "__main__":
    main()
