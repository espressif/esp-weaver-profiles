#!/bin/bash
# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
#
# SPDX-License-Identifier: Apache-2.0

# Runs aioespweaver's profile validator and index tool over this repository.
#
#   tools/build_index.sh . --validate    validate the files, as CI does on a pull request
#   tools/build_index.sh .               write index.json
#   tools/build_index.sh . --check       say whether index.json is current
#
# The tool, and the version 1 schema, content hash, product categories, and
# index format it applies, come from aioespweaver — the same code the
# integration runs at runtime. Requires Python 3.14+ with
# `pip install -r requirements.txt`.

set -euo pipefail

exec "${PYTHON:-python3}" -m aioespweaver.profiles.build_index "$@"
