import concurrent.futures as cf
import io
import json
import os
import random
import sys
import threading
import time
from pathlib import Path

import tinker
from PIL import Image
from remotezip import RemoteZip
from tinker_cookbook import renderers, tokenizer_utils

from items import HUB, load, prompt

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
C = {"mode": "select", "effort": 0.5, "max_tokens": 16384, "limit": 0, "parallel": 48}
C.update({k: type(C[k])(v) for k, v in (a.split("=", 1) for a in sys.argv[2:])})
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
FILE, TL = threading.Lock(), threading.local()
RENDERER = renderers.get_renderer("tml_v0", tokenizer_utils.get_tokenizer("thinkingmachines/Inkling-2-Mini"))


def image(path):
    if not hasattr(TL, "zips"):
        TL.zips = {}
    name = "Designer_supervision.zip" if path.startswith("Designer") else "renders_annotated.zip"
    for attempt in range(6):
        try:
            if name not in TL.zips:
                TL.zips[name] = RemoteZip(HUB + name)
            return Image.open(io.BytesIO(TL.zips[name].read(path))).convert("RGB")
        except Exception as exc:
            print("image error", repr(exc)[:200], flush=True)
            TL.zips.pop(name, None)
            time.sleep(2 ** attempt)
    raise RuntimeError(path)


def one(sampler, step, item):
    p = prompt(item, C["mode"])
    parts = p["user"].split("<image>")
    content = [{"type": "text", "text": parts[0]}]
    for path, text in zip(p["images"], parts[1:], strict=True):
        content += [{"type": "image", "image": image(path)}, {"type": "text", "text": text}]
    ids = RENDERER.build_generation_prompt([{"role": "system", "content": p["system"]}, {"role": "user", "content": content}], effort=C["effort"])
    t0 = time.time()
    for attempt in range(8):
        try:
            seq = sampler.sample(ids, 1, tinker.SamplingParams(max_tokens=C["max_tokens"], temperature=1.0, stop=RENDERER.get_stop_sequences())).result(timeout=1200).sequences[0]
            break
        except Exception as exc:
            print("sample error", repr(exc)[:200], flush=True)
            time.sleep(2 ** attempt)
    c = RENDERER.parse_response(list(seq.tokens))[0]["content"]
    text, thinking = (c, "") if isinstance(c, str) else ("".join(x.get(k, "") for x in c if x.get("type") == k) for k in ("text", "thinking"))
    r = {"step": step, "text": text, "thinking": thinking[-3000:], "prompt_tokens": ids.length, "gen_tokens": len(seq.tokens), "seconds": round(time.time() - t0, 1)}
    with FILE:
        with open(OUT / "answers.jsonl", "a") as f:
            f.write(json.dumps(r) + "\n")
        print(step, r["prompt_tokens"], r["gen_tokens"], r["seconds"], repr(text[:110]), flush=True)


items = list(load(".").items())
random.Random(0).shuffle(items)
items = items[:C["limit"] or None]
client = tinker.ServiceClient()
sampler = client.create_sampling_client(base_model=MODEL)
with cf.ThreadPoolExecutor(C["parallel"]) as pool:
    jobs = [pool.submit(one, sampler, s, i) for s, i in items]
    failed = [repr(j.exception())[:200] for j in jobs if j.exception()]
print("done", len(items), "failed", len(failed), failed[:5], flush=True)
client.close("success")
