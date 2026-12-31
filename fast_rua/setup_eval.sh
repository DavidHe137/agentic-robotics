#!/bin/bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W" && cd "$W"
git init -q rua && git -C rua fetch -q --depth 1 https://github.com/roboterax/Fast-RUA 5c2f02c3d39a2fb89b7c31e9df61e7ded58ababc && git -C rua checkout -q FETCH_HEAD
bash rua/harness/scripts/setup/setup_libero.sh > libero_setup.log 2>&1 &
uv venv -q -p 3.11 hv
uv pip install -q -p hv/bin/python --index https://download.pytorch.org/whl/cpu torch==2.7.0 torchvision==0.22.0
git clone -q --depth 1 https://github.com/facebookresearch/sam3 sam3
uv pip install -q -p hv/bin/python -r rua/harness/requirements.txt ./sam3 timm einops pycocotools psutil triton==3.3.1 "setuptools<80"
hv/bin/python "$HERE/patch_sam3_cpu.py" rua/harness/services/sam3_server.py hv/lib/python3.11/site-packages/sam3 sam3_cpu.py
curl -sSL --retry 5 -o sam3.pt https://www.modelscope.cn/models/facebook/sam3/resolve/master/sam3.pt
echo "9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e  sam3.pt" | sha256sum -c
wait %1 || { tail -30 libero_setup.log; exit 1; }
