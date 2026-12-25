#!/usr/bin/env bash
# One uni-robot-agent episode: ura.sh SUITE TASK INIT rgb|depth EFFORT TIMEOUT_S OUT PORT
set -uo pipefail
suite=$1 task=$2 init=$3 mode=$4 effort=$5 limit=$6 out=$7 port=$8
id=${suite}_t${task}_i${init}
depth=--no-depth; [ "$mode" = depth ] && depth=--depth
mkdir -p "$out"
"$ENVS/sim/bin/python" -m uni_robot_agent.integrations.libero_pro.server --native-root "$REPOS/lpro" \
  --suite "$suite" --task "$task" --init-state-index "$init" --seed 0 --run-id "$id" \
  --output-dir "$out/env-$id" $depth --port "$port" > "$out/$id.server.log" 2>&1 &
server=$!
mkdir -p "/tmp/cwd/$id"; cd "/tmp/cwd/$id"
for _ in $(seq 90); do curl -s -o /dev/null "localhost:$port/info" && break; sleep 2; done
t=$(date +%s)
UNI_ROBOT_AGENT_API_KEY=proxy timeout $((limit + 300)) "$ENVS/agent/bin/uni-robot-agent" run --integration libero_pro \
  --env-url "http://127.0.0.1:$port" --model inkling-2-mini --action-profile direct --no-sam3 \
  --provider-url "http://127.0.0.1:8080/$id/v1" --provider-profile omnirouter.chat_completions \
  --codex-web-search disabled --reasoning-effort "$effort" --episode-timeout-s "$limit" \
  --context-policy observation_window --context-observation-horizon 3 \
  --output-dir "$out/agent-$id" > "$out/$id.agent.log" 2>&1
code=$?
outcome=$(curl -s "localhost:$port/outcome")
info=$(curl -s "localhost:$port/info")
jq -nc --arg id "$id" --arg mode "$mode" --arg effort "$effort" --argjson code $code --argjson s $(($(date +%s) - t)) \
  --argjson outcome "${outcome:-null}" --argjson info "${info:-null}" \
  '{id:$id,mode:$mode,effort:$effort,exit:$code,wall_s:$s,outcome:$outcome,instruction:$info.task}' | tee -a "$out/results.jsonl"
kill $server; wait $server 2>/dev/null
