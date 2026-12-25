#!/usr/bin/env bash
# X-Harness on one task: xap.sh SUITE TASK online|evolve EFFORT OUT
set -uo pipefail
task=${1}_t$2 tier=$3 effort=$4 out=$5
export LIBERO_CONFIG_PATH=$out/libero PYTHONPATH=$REPOS/lpro XHARNESS_PERCEPTION_URL=http://127.0.0.1:8765
export OPENAI_API_KEY=proxy OPENAI_BASE_URL=http://127.0.0.1:8080/$tier-$task/v1
mkdir -p "$out/libero"; n=$REPOS/lpro/libero/libero
printf "benchmark_root: $n\nbddl_files: $n/bddl_files\ninit_states: $n/init_files\nassets: $n/assets\ndatasets: $n/datasets\n" > "$out/libero/config.yaml"
x="$ENVS/xsim/bin/python $(dirname "$0")/xap_run.py"
vlm="--vlm-provider local --vlm-model inkling-2-mini --vlm-effort $effort --vlm-max-tokens 48000"
test="run --benchmark libero --task $task --policy none --split test --allow-test --test-log $out/test_log.jsonl"
if [ "$tier" = online ]; then
  $x $test --seeds 0,1 --tier full_online $vlm --out "$out/$task.online.json" --replay "$out/$task.online.html" 2>&1 | tee "$out/$task.online.log"
else
  $x evolve --benchmark libero --task $task --policy none $vlm --rounds 8 --cache "$out/$task.cache.jsonl" \
    --out "$out/programs-$task/$task.py" 2>&1 | tee "$out/$task.evolve.log"
  $x $test --seeds 0-19 --program "$out/programs-$task/$task.py" --out "$out/$task.test.json" 2>&1 | tee "$out/$task.test.log"
fi
