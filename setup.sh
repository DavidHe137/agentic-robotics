#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export USER=${USER:-$(id -un)}
[ -d pear ] || git clone -q https://github.com/mit-han-lab/pear
git -C pear checkout -q dfcd661046bc4407b98760c41b2fc4356484fbed
WORK_DIR=$PWD/simulator bash pear/scripts/install.sh libero
