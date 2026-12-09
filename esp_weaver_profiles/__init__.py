# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
#
# SPDX-License-Identifier: Apache-2.0

"""The ESP-Weaver product profiles, as files.

This package is data: the product profiles of the profile repository
(``vendors/``) and the index of them (``index.json``). It holds no logic for
reading them.

The paths below are all there is to the interface::

    from esp_weaver_profiles import INDEX_FILE, ROOT, VENDORS_DIR

A product's file is ``ROOT / path``, with ``path`` as the index gives it.
"""

from pathlib import Path
from typing import Final

_HERE: Final = Path(__file__).resolve().parent

# Installed, the files sit beside this module. In a checkout of the
# repository they sit at its root, one level up.
ROOT: Final[Path] = _HERE if (_HERE / "vendors").is_dir() else _HERE.parent

# One directory per vendor; in it, one YAML file per product.
VENDORS_DIR: Final[Path] = ROOT / "vendors"

# What ``vendors/`` holds: each product's identity, labels, model, content
# hash and path relative to ``ROOT``.
INDEX_FILE: Final[Path] = ROOT / "index.json"

__all__ = ["INDEX_FILE", "ROOT", "VENDORS_DIR"]
