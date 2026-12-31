import json
import os
import random
import sys
import time

import tinker
from conv import R, to_messages
from tinker_cookbook.renderers import TrainOnWhat
from tinker_cookbook.supervised.common import datum_from_model_input_weights

C = {"data": "data", "bench": "libero", "model": "thinkingmachines/Inkling-2-Mini:peft:65536:free",
     "rank": 32, "lr": 2e-4, "batch": 8, "epochs": 2, "limit": 0, "steps": 0, "name": "fast-rua-sft"}
C.update({k: type(C[k])(v) for k, v in (a.split("=", 1) for a in sys.argv[1:])})
T0 = time.time()


def log(**row):
    print(json.dumps({**row, "t": round(time.time() - T0)}), flush=True)
    with open("train_log.jsonl", "a") as f:
        f.write(json.dumps({**row, "t": round(time.time() - T0)}) + "\n")


def episodes():
    last = {}
    for line in open(f"{C['data']}/train.index.jsonl"):
        r = json.loads(line)
        ep, turn = r["id"].rsplit("/", 1)
        if ep.startswith(C["bench"]) and (ep not in last or turn > last[ep][0]):
            last[ep] = (turn, r["offset"], r["bytes"])
    out = []
    with open(f"{C['data']}/train.jsonl", "rb") as f:
        for ep, (_, offset, size) in sorted(last.items()):
            f.seek(offset)
            out.append(json.loads(f.read(size)))
    return out[:C["limit"] or None]


def datum(row):
    msgs = to_messages(row["messages"], row["tools"], C["data"] + "/")
    x, w = R.build_supervised_example(msgs, TrainOnWhat.ALL_ASSISTANT_MESSAGES, effort=0.0)
    return datum_from_model_input_weights(x, w, 65536), float(w.sum())


log(config=C)
rows = episodes()
service = tinker.ServiceClient()
trainer = service.create_lora_training_client(base_model=C["model"], rank=C["rank"])
trainer = trainer.result() if hasattr(trainer, "result") else trainer
log(episodes=len(rows), trainer="ready")
order = [i for e in range(C["epochs"]) for i in random.Random(e).sample(range(len(rows)), len(rows))]
steps = C["steps"] or len(order) // C["batch"]
per_epoch = len(rows) // C["batch"]
for k in range(steps):
    batch = [datum(rows[i]) for i in order[k * C["batch"]:(k + 1) * C["batch"]]]
    fb = [trainer.forward_backward([d], loss_fn="cross_entropy") for d, _ in batch]
    opt = trainer.optim_step(tinker.AdamParams(learning_rate=C["lr"], beta1=0.9, beta2=0.95, eps=1e-8))
    loss = sum(f.result(timeout=18000).metrics["loss:sum"] for f in fb)
    opt.result(timeout=18000)
    log(step=k + 1, of=steps, loss_per_token=round(loss / sum(w for _, w in batch), 4), tokens=sum(d.model_input.length for d, _ in batch))
    if (k + 1) % per_epoch == 0 or k + 1 == steps:
        ttl = 30 * 86400
        log(ckpt=k + 1, sampler=trainer.save_weights_for_sampler(name=f"{C['name']}-{k + 1}", ttl_seconds=ttl).result(timeout=3600).path,
            state=trainer.save_state(name=f"{C['name']}-{k + 1}", ttl_seconds=ttl).result(timeout=3600).path)
service.close("success")
