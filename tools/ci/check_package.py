#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
#
# SPDX-License-Identifier: Apache-2.0

"""Check that the installed esp-weaver-profiles package is this checkout.

Run with the interpreter the built wheel was installed into, from anywhere:

    /path/to/venv/bin/python tools/ci/check_package.py

It fails unless the package was imported from outside the checkout and holds
the checkout's ``index.json`` and every product file, byte for byte, and
nothing else under ``vendors/``.
"""

from pathlib import Path
import sys

REPOSITORY = Path(__file__).resolve().parents[2]

# The checkout must not shadow the installed package.
sys.path[:] = [
    entry
    for entry in sys.path
    if Path(entry or ".").resolve() not in (REPOSITORY, REPOSITORY / "tools" / "ci")
]

import esp_weaver_profiles  # noqa: E402


def _profiles(vendors: Path) -> dict[str, bytes]:
    """Return every product file under a ``vendors`` directory, by path."""
    return {
        path.relative_to(vendors).as_posix(): path.read_bytes()
        for path in sorted(vendors.rglob("*.yaml"))
    }


def _problems() -> list[str]:
    """Return what differs between the installed package and the checkout."""
    root = esp_weaver_profiles.ROOT
    if root == REPOSITORY:
        return ["the package was imported from the checkout, not from an install"]

    problems: list[str] = []
    if not esp_weaver_profiles.INDEX_FILE.is_file():
        problems.append("index.json is missing")
    elif (
        esp_weaver_profiles.INDEX_FILE.read_bytes()
        != (REPOSITORY / "index.json").read_bytes()
    ):
        problems.append("index.json differs from the checkout's")

    expected = _profiles(REPOSITORY / "vendors")
    installed = _profiles(esp_weaver_profiles.VENDORS_DIR)
    problems.extend(f"missing: vendors/{name}" for name in expected.keys() - installed.keys())
    problems.extend(f"unexpected: vendors/{name}" for name in installed.keys() - expected.keys())
    problems.extend(
        f"differs: vendors/{name}"
        for name in expected.keys() & installed.keys()
        if expected[name] != installed[name]
    )
    if not expected:
        problems.append("the checkout has no product files")

    others = sorted(
        path.relative_to(root).as_posix()
        for path in esp_weaver_profiles.VENDORS_DIR.rglob("*")
        if path.is_file() and path.suffix != ".yaml"
    )
    problems.extend(f"unexpected: {name}" for name in others)
    return problems


def main() -> int:
    """Report the differences; return the exit status."""
    problems = _problems()
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    count = len(_profiles(esp_weaver_profiles.VENDORS_DIR))
    print(f"{esp_weaver_profiles.ROOT}: index.json and {count} product files match the checkout")
    return 0


if __name__ == "__main__":
    sys.exit(main())
