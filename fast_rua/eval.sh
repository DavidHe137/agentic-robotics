#!/bin/bash
# usage: eval.sh NAME MODEL EFFORT SHARD SHARDS SEEDS
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
H=$W/rua/harness
OUT=$W/out/$1; mkdir -p "$OUT"
cd "$W"
hv/bin/python sam3_cpu.py --fp32-weights --checkpoint sam3.pt --cache-images 64 > "$OUT/sam3.log" 2>&1 &
"$TK" -W ignore "$HERE/gateway.py" 48710 "$2" "$3" > "$OUT/gateway.log" 2>&1 &
for i in $(seq 480); do sleep 5; grep -q listening "$OUT/sam3.log" && grep -q ready "$OUT/gateway.log" && break; done
grep -q listening "$OUT/sam3.log" && grep -q ready "$OUT/gateway.log" || exit 1
export H OUT W OPENAI_API_KEY=x PYTHONPATH=$H/src
episode() {
  cd "$H"
  timeout 7200 "$W/hv/bin/python" -m rua_harness.benches.run --bench libero --task "$1" --seed "$2" --profile libero \
    --python "$H/.venvs/bench-libero/bin/python" --env-file "$H/.bench-data/libero-pro/env.sh" --out "$OUT/episodes" \
    --set api=openai --set api_base=http://127.0.0.1:48710/v1 --set model=inkling --set sam3_url=http://127.0.0.1:18300 \
    --set responses=false --set stream=false --set reasoning_effort= --set depth=true --set max_turns=60 --set budget_s=6000 \
    --set cell_idle_s=1800 --set cell_total_s=5400 --set images_max=20 --set images_low=14 2>&1 | grep '^{"record"' | tee -a "$OUT/results.jsonl"
}
export -f episode
i=0
for seed in ${6//,/ }; do for suite in libero_spatial libero_object libero_goal libero_10; do for t in 0 1 2 3 4 5 6 7 8 9; do
  [ $((i % $5)) = "$4" ] && echo "${suite}_t$t $seed"; i=$((i + 1))
done; done; done | xargs -P 2 -L 1 bash -c 'episode $0 $1'
kill %1 %2; wait
