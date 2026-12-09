#!/bin/bash
# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
#
# SPDX-License-Identifier: Apache-2.0

# Publishes a pull request's profile index on the `ci-indexes` branch, or
# removes it. Run by .github/workflows/profile_index.yml.
#
#   publish_profile_index.sh <pull number> <index.json>   publish
#   publish_profile_index.sh <pull number>                remove
#
# The branch is cloned afresh each time and the push retried when another
# run got there first. It is created, with a README, on the first publish.

set -euo pipefail

PULL="${1:?pull request number}"
INDEX="${2:-}"
BRANCH="ci-indexes"
# INDEX_REMOTE overrides the remote, for trying the script against a local
# bare repository.
if [ -z "${INDEX_REMOTE:-}" ]; then
    INDEX_REMOTE="https://x-access-token:${GITHUB_TOKEN:?}@github.com/${GITHUB_REPOSITORY:?}.git"
fi
REMOTE="${INDEX_REMOTE}"
TARGET="pr-${PULL}"
WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

if [ -n "${INDEX}" ] && [ ! -f "${INDEX}" ]; then
    echo "${INDEX}: no such file" >&2
    exit 1
fi

for attempt in 1 2 3 4 5; do
    rm -rf "${WORK}/repo"
    if git clone --quiet --depth 1 --branch "${BRANCH}" "${REMOTE}" "${WORK}/repo" 2>/dev/null; then
        :
    else
        git init --quiet --initial-branch "${BRANCH}" "${WORK}/repo"
        git -C "${WORK}/repo" remote add origin "${REMOTE}"
        cat > "${WORK}/repo/README.md" <<'EOF'
# Profile indexes of open pull requests

Written by CI (`.github/workflows/profile_index.yml`), one directory per
pull request that changes `vendors/`: `pr-<number>/index.json` is the index
of that pull request's profiles at its latest commit, built by this
repository's `tools/build_profile_index.py`. ESP-Weaver reads it when the pull
request number is typed in the first step of **Add device** (the field is not
shown in the current release), so a vendor tries a profile before it merges. Directories are removed as pull requests close.

Nothing here is merged anywhere; do not edit by hand.
EOF
    fi

    cd "${WORK}/repo"
    git config user.name "github-actions[bot]"
    git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

    if [ -n "${INDEX}" ]; then
        mkdir -p "${TARGET}"
        cp "${OLDPWD}/${INDEX}" "${TARGET}/index.json"
        MESSAGE="ci: index for #${PULL}"
    else
        rm -rf "${TARGET}"
        MESSAGE="ci: drop the index of #${PULL}"
    fi
    git add -A
    if git diff --cached --quiet; then
        echo "${BRANCH}/${TARGET}: nothing to change"
        exit 0
    fi
    git commit --quiet -m "${MESSAGE}"
    if git push --quiet origin "HEAD:refs/heads/${BRANCH}"; then
        echo "${BRANCH}/${TARGET}: published"
        exit 0
    fi
    echo "push rejected (attempt ${attempt}); another run got there first, retrying" >&2
    cd "${OLDPWD}"
    sleep $((attempt * 3))
done

echo "could not push to ${BRANCH} after 5 attempts" >&2
exit 1
