#!/bin/bash
# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
#
# SPDX-License-Identifier: Apache-2.0

# gitlab-ci script to push current tested revision (tag or branch) to github

set -ex

if [ -n "${CI_COMMIT_TAG}" ]; then
    # for tags
    git push github "${CI_COMMIT_TAG}"
else
    # Mirror GitLab's default branch to GitHub's default branch (main).
    TARGET_BRANCH="${GH_TARGET_BRANCH:-main}"
    git push github "${CI_COMMIT_SHA}:refs/heads/${TARGET_BRANCH}"
fi
