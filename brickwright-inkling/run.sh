#!/usr/bin/env bash
# run.sh EFFORT ARMS(comma) NAME...
set -uo pipefail
here=$(dirname "$(realpath "$0")") effort=$1 arms=$2; shift 2
export here effort py=$BW/.venv/bin/python
one() {
  script=build; [ "$1" = alone ] && script=alone
  timeout 80m "$py" "$here/$script.py" "$2" "$OUT" "$effort" > "$OUT/$1-$2.log" 2>&1
  echo "$1 $2 exit $?"
  timeout 5m "$py" "$here/score.py" "$2" "$1" "$OUT" 2>&1 | tail -c 700
}
export -f one
for n in "$@"; do for a in ${arms//,/ }; do echo "$a $n"; done; done | xargs -P 4 -L 1 bash -c 'one $0 $1'
