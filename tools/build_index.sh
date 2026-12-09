#!/bin/bash
# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
#
# SPDX-License-Identifier: Apache-2.0

# Runs this repository's self-contained index tool.
#
#   tools/build_index.sh . --validate    validate the files, as CI does on a pull request
#   tools/build_index.sh .               write index.json
#   tools/build_index.sh . --check       say whether index.json is current
#
# The bundled profilelib implements the same version 1 schema, content hash,
# product categories, and index format as the integration. It needs only
# Python with PyYAML and voluptuous (requirements.txt), not Home Assistant.

set -euo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
exec "${PYTHON:-python3}" "${HERE}/tools/build_profile_index.py" "$@"
