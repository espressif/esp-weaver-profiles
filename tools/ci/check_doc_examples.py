# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
#
# SPDX-License-Identifier: Apache-2.0

"""Every complete profile example in this repository's docs must validate.

The README and the format document are what vendors copy from, so a
broken example (a missing ``model``, a placeholder ``entities``) is a
broken first submission. A yaml block counts as a profile example when
it parses to a mapping that carries the ``version`` and ``vendor``
keys, or a ``devices`` / ``services`` block: the latter shape is a
profile fragment, and is validated as a whole file too, so a fragment
that cannot stand as a complete profile fails here and must be
completed or marked as code, not yaml.

Run from anywhere; the repository root is found from this file::

    python tools/ci/check_doc_examples.py
"""

from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import yaml

from profilelib.schema import ProfileError, validate_profile

REPO_ROOT = Path(__file__).resolve().parents[2]
YAML_BLOCK = re.compile(r"```yaml\n(.*?)```", re.DOTALL)
DOCUMENTS = ("README.md", "docs/profile_format.md", "docs/profile_format_zh.md")


def main() -> int:
    """Validate every complete profile example in the documents."""
    found = 0
    failures: list[str] = []
    for name in DOCUMENTS:
        document = REPO_ROOT / name
        for number, block in enumerate(
            YAML_BLOCK.findall(document.read_text(encoding="utf-8")), start=1
        ):
            parsed = yaml.safe_load(block)
            if not (
                isinstance(parsed, dict)
                and (
                    {"version", "vendor"} <= parsed.keys()
                    or {"devices", "services"} & parsed.keys()
                )
            ):
                continue
            found += 1
            try:
                validate_profile(parsed, f"{name} yaml block {number}")
            except ProfileError as err:
                failures.append(str(err))
    if failures:
        print("\n".join(failures))
        return 1
    if not found:
        print("no complete profile example found in the documents")
        return 1
    print(f"{found} doc example(s) validate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
