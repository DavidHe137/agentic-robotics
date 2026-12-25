#!/usr/bin/env bash
# Pinned harnesses, LIBERO-PRO (it contains the four original LIBERO suites) and three environments.
set -euo pipefail
mkdir -p "$REPOS" "$ENVS"
get() { git clone -q --filter=blob:none "https://github.com/$1" "$REPOS/$2" && git -C "$REPOS/$2" checkout -q "$3"; }
get Open-RUA/uni-robot-agent ura 96c72ba9dc6f840deac8ff5cba001c91f4100bd2 &
get google-research/x-as-policies xap b718c9dc634a45c3f607bcd76e4f656842b07f32 &
get Zxy-MLlab/LIBERO-PRO lpro eafdb809426b13153aa1e4c42d6601844217dfec &
wait
sim="mujoco==3.3.0 bddl==1.0.1 torch==2.16.0 pyyaml easydict termcolor h5py cloudpickle gym==0.25.2 future matplotlib numpy<2 opencv-python-headless<4.11"
uv venv -q -p 3.12 "$ENVS/agent"
uv venv -q -p 3.11 "$ENVS/sim"
uv venv -q -p 3.11 "$ENVS/xsim"
uv pip install -q -p "$ENVS/agent/bin/python" "$REPOS/ura" fastapi uvicorn httpx
uv pip install -q -p "$ENVS/sim/bin/python" --torch-backend cpu $sim robosuite==1.4.0 "$REPOS/ura[benchmarks]"
uv pip install -q -p "$ENVS/xsim/bin/python" --torch-backend cpu $sim robosuite==1.4.1 torchvision transformers==5.27.1 "$REPOS/xap[ws,perception]"
