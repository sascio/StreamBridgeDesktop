#!/usr/bin/env python3
"""Verify that every generated Compose resource accessor used in Kotlin exists.

`Res.string.*`, `Res.drawable.*` and `Res.font.*` are generated from
`composeApp/src/commonMain/composeResources`. A typo or a stale key name after a
rename only fails at compile time on a machine with a JDK, so this script checks
the same thing statically and fails fast with the exact missing keys.

Run:  python3 scripts/rebrand/verify_resources.py
"""

from __future__ import annotations

import collections
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "composeApp/src/commonMain/composeResources"

STRING_ELEMENT = re.compile(r"<(string|plurals|string-array)\s+name=\"([^\"]+)\"")
ACCESSOR = {
    "string": re.compile(r"Res\.string\.([A-Za-z0-9_]+)"),
    "drawable": re.compile(r"Res\.drawable\.([A-Za-z0-9_]+)"),
    "font": re.compile(r"Res\.font\.([A-Za-z0-9_]+)"),
}


def main() -> int:
    if not RES.is_dir():
        print(f"missing resource root: {RES}", file=sys.stderr)
        return 1

    problems: list[str] = []

    # String keys, and duplicate keys inside a single locale file (a build error).
    keys: set[str] = set()
    for path in sorted(RES.rglob("values*/*.xml")):
        try:
            ET.parse(path)
        except ET.ParseError as error:
            problems.append(f"{path.relative_to(ROOT)}: not well-formed ({error})")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        seen = collections.Counter(m.group(2) for m in STRING_ELEMENT.finditer(text))
        for name, count in seen.items():
            if count > 1:
                problems.append(f"{path.relative_to(ROOT)}: duplicate key {name!r}")
        keys.update(seen)

    available = {
        "drawable": {p.stem for p in (RES / "drawable").iterdir() if p.is_file()},
        "font": {p.stem for p in (RES / "font").iterdir() if p.is_file()},
        "string": keys,
    }

    used: dict[str, set[str]] = {kind: set() for kind in ACCESSOR}
    for path in (ROOT / "composeApp/src").rglob("*.kt"):
        text = path.read_text(encoding="utf-8", errors="replace")
        for kind, pattern in ACCESSOR.items():
            used[kind].update(pattern.findall(text))

    for kind, names in used.items():
        for name in sorted(names - available[kind]):
            problems.append(f"Res.{kind}.{name} is used but not defined")

    # Every XML file in the resource tree must at least parse.
    for path in RES.rglob("*.xml"):
        try:
            ET.parse(path)
        except ET.ParseError as error:
            problems.append(f"{path.relative_to(ROOT)}: not well-formed ({error})")

    if problems:
        print(f"Resource verification failed ({len(problems)} problem(s)):")
        for problem in problems[:60]:
            print("  ", problem)
        if len(problems) > 60:
            print(f"   ... and {len(problems) - 60} more")
        return 1

    print(
        "Resource verification passed: "
        f"{len(used['string'])} string accessors against {len(available['string'])} keys, "
        f"{len(used['drawable'])} drawable accessors against {len(available['drawable'])} drawables, "
        f"{len(used['font'])} font accessors against {len(available['font'])} fonts."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
