import concurrent.futures as cf
import json
import os
import queue
import random
import sys
import time
from pathlib import Path

import numpy as np
import tinker
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.supervised.common import datum_from_model_input_weights

sys.path.insert(0, str(Path(__file__).parent))
import harness as H  # noqa: E402
import loc_prompt as L  # noqa: E402

C = json.loads((Path(__file__).parent / "localize.json").read_text())
C.pop("arms", None)
C.update(json.loads(os.environ.get("ARM") or "{}"))
OUT = Path(sys.argv[1])
FAKE = bool(os.environ.get("FAKE"))
EVAL_L90 = [0, 6, 9, 13, 18, 20, 22, 27, 28, 30, 33, 36, 39, 47, 56, 61, 66, 70, 74, 85]
TASKS = {"classic": [(s, t) for s in ("libero_spatial", "libero_object", "libero_goal", "libero_10") for t in range(10)],
         "l90": [("libero_90", t) for t in range(90) if t not in EVAL_L90], "eval": [("libero_90", t) for t in EVAL_L90]}
BOX = ((-12, 12), (-12, 12), (-10, 8))
POOL = queue.Queue()


def log(row, name="steps.jsonl"):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "a") as f:
        f.write(json.dumps(row) + "\n")
    if name == "steps.jsonl":
        print(json.dumps(row), flush=True)
        if C.get("push") and not FAKE:
            os.system(f"cd {OUT} && git add *.jsonl && git commit -qm 'localize progress' && (git push -q origin HEAD:{C['push']} || "
                      f"(git pull -q --rebase origin {C['push']} && git push -q origin HEAD:{C['push']}))")


def make_frames(tasks, per_task, seed, trials):
    rng = random.Random(seed)
    jobs = []
    for suite, task in tasks:
        for k in range(per_task):
            d = None if k % 2 == 0 else [rng.uniform(*b) for b in BOX]
            jobs.append(({"suite": suite, "task_id": task, "trial_id": rng.choice(trials)}, d))

    def one(j):
        env, d = j
        s = POOL.get()
        try:
            s.env_args, s.history = env, []
            r = s.call(None if d is None else {"arm": dict(zip(("x", "y", "z", "roll", "pitch", "yaw"), [*d, 0, 0, 0])), "gripper": {"width": 0}})
        except Exception as exc:
            print("frame failed", env, repr(exc)[:200], flush=True)
            return None
        finally:
            POOL.put(s)
        ex = r.get("extras") or {}
        if r["images"] is None or not ex.get("objects_world") or (d is not None and r["outcome"] != "reached"):
            return None
        return {"env": env, "state": r["state"], "av": r["images"][0], "wr": r["images"][1], "objects": L.base_frame(ex)}

    with cf.ThreadPoolExecutor(C["sims"]) as ex:
        return [f for f in ex.map(one, jobs) if f is not None]


def ask(sampler, f, direct):
    names = list(f["objects"])
    if FAKE:
        return {n: (np.array(p) + 2).tolist() for n, p in f["objects"].items()}, 0
    msgs = L.messages(f["state"], f["av"], f["wr"], names)
    for attempt in range(5):
        try:
            if direct:
                p = RENDERER.build_generation_prompt(msgs, effort=0)
                p = tinker.ModelInput(chunks=[*p.chunks, tinker.types.EncodedTextChunk(tokens=L.MODEL_TEXT)])
                params = tinker.SamplingParams(max_tokens=40 + 30 * len(names), temperature=C["temperature"], stop=RENDERER.get_stop_sequences())
                toks = list(sampler.sample(p, 1, params).result().sequences[0].tokens)
                text = TOK.decode([t for t in toks if t < 200000])
            else:
                p = RENDERER.build_generation_prompt(msgs, effort=C["effort"])
                params = tinker.SamplingParams(max_tokens=8192, temperature=C["temperature"], stop=RENDERER.get_stop_sequences())
                toks = list(sampler.sample(p, 1, params).result().sequences[0].tokens)
                content = RENDERER.parse_response(toks)[0]["content"]
                parts = content if isinstance(content, list) else [{"type": "text", "text": content}]
                text = "".join(x.get("text", "") for x in parts if x.get("type") == "text")
            break
        except Exception as exc:
            print("sample error", repr(exc)[:200], flush=True)
            time.sleep(min(60, 2 ** attempt))
    else:
        return {}, 0
    try:
        return L.parse(text, names), len(toks)
    except Exception:
        return {}, len(toks)


def evaluate(sampler, frames, direct, name, mean):
    with cf.ThreadPoolExecutor(C["streams"]) as ex:
        res = list(ex.map(lambda f: ask(sampler, f, direct), frames))
    err, base, missing = [], [], 0
    for f, (pred, n) in zip(frames, res):
        log({"eval": name, "env": f["env"], "tool": [f["state"]["arm"][k] for k in "xyz"], "true": f["objects"], "pred": pred, "tok": n}, "localize.jsonl")
        for k, p in f["objects"].items():
            base.append(np.array(p) - mean)
            if k in pred:
                err.append(np.array(pred[k]) - np.array(p))
            else:
                missing += 1
    err, base = np.array(err).reshape(-1, 3), np.array(base)
    d = np.linalg.norm(err, axis=1)
    log({"eval": name, "direct": direct, "frames": len(frames), "objects": len(base), "missing": missing,
         "mae_xyz": np.abs(err).mean(0).round(2).tolist() if len(err) else None, "bias_xyz": err.mean(0).round(2).tolist() if len(err) else None,
         "median_3d": round(float(np.median(d)), 2) if len(err) else None, "within3": round(float((d < 3).mean()), 3) if len(err) else None,
         "within5": round(float((d < 5).mean()), 3) if len(err) else None,
         "predict_mean_mae_xyz": np.abs(base).mean(0).round(2).tolist(), "predict_mean_median_3d": round(float(np.median(np.linalg.norm(base, axis=1))), 2),
         "gen_tokens": int(np.mean([n for _, n in res]))})


def main():
    log({"config": C, "model": H.MODEL})
    for i in range(C["sims"]):
        POOL.put(H.Sim({}, OUT / f"sim_log{i}"))
    t0 = time.time()
    ev = make_frames(TASKS["eval"], C["eval_per_task"], 1, [0, 1, 2])
    held = make_frames(TASKS["classic"][5::10] + TASKS["classic"][9::10], 4, 2, [40, 41, 42, 43])
    train = [f for split in C["train"] for f in make_frames(TASKS[split], C["per_task"], 3 + C["seed"], list(range(3, 40)))]
    while not POOL.empty():
        POOL.get().close()
    random.Random(C["seed"]).shuffle(train)
    train = train[:C["n_train"]]
    labels = [f["objects"] for f in train]
    mean = np.mean([p for f in (train or ev) for p in f["objects"].values()], axis=0)
    log({"frames": {"eval": len(ev), "heldout_classic": len(held), "train": len(train)}, "gen_s": round(time.time() - t0),
         "objects_per_frame": round(float(np.mean([len(f["objects"]) for f in ev])), 1), "label_mean": mean.round(1).tolist()})
    service = None if FAKE else tinker.ServiceClient()
    sampler = None
    if not FAKE:
        sampler = service.create_sampling_client(base_model=H.MODEL)
        sampler = sampler.result() if hasattr(sampler, "result") else sampler
    if C["eval_base"]:
        evaluate(sampler, ev[:C["n_think"]], False, "base/l90eval/think", mean)
        evaluate(sampler, ev, True, "base/l90eval/direct", mean)

    def datum(i):
        f = train[i]
        mi, w = RENDERER.build_supervised_example(L.messages(f["state"], f["av"], f["wr"], list(f["objects"]), label=labels[i]), effort=0)
        return datum_from_model_input_weights(mi, w)

    if train and FAKE:
        print("datum tokens", datum(0).model_input.length, json.dumps(L.messages(train[0]["state"], train[0]["av"], train[0]["wr"], list(train[0]["objects"]), labels[0])[-1])[:400])
    if train and not FAKE:
        t = time.time()
        log({"trainer": "requested"})
        for attempt in range(20):
            try:
                trainer = service.create_lora_training_client(base_model=H.MODEL, rank=C["rank"]).result(timeout=300)
                break
            except Exception as exc:
                log({"trainer": "retry", "error": repr(exc)[:200]})
        log({"trainer": "ready", "waited_s": round(time.time() - t)})
        order = [i for e in range(C["epochs"]) for i in random.Random(e).sample(range(len(train)), len(train))]
        n, B = len(order), C["batch"]
        evals = {int(n * f) // B * B for f in C["eval_at"]}
        for s in range(0, n, B):
            t = time.time()
            with cf.ThreadPoolExecutor(4) as ex:
                batch = list(ex.map(datum, order[s:s + B]))
            fbs = [trainer.forward_backward([d], loss_fn="cross_entropy") for d in batch]
            op = trainer.optim_step(tinker.AdamParams(learning_rate=C["lr"] * (1 - s / n if C["decay"] else 1), beta1=0.9, beta2=0.95, eps=1e-8))
            ms = [f.result(timeout=18000).metrics for f in fbs]
            m = {"loss:sum": sum(x.get("loss:sum", 0) for x in ms)}
            op.result()
            wsum = sum(float(np.sum(d.loss_fn_inputs["weights"].data)) for d in batch)
            log({"train": s + len(batch), "loss": round(m.get("loss:sum", 0) / max(1.0, wsum), 4), "s": round(time.time() - t, 1)}, "train.jsonl")
            if (s // B) % 10 == 0:
                log({"progress": s + len(batch), "of": n, "loss": round(m.get("loss:sum", 0) / max(1.0, wsum), 4), "s_per_batch": round(time.time() - t, 1)})
            if s + len(batch) in evals and s + len(batch) < n:
                evaluate(trainer.save_weights_and_get_sampling_client().result(), ev, True, f"n{s + len(batch)}/l90eval/direct", mean)
        path = trainer.save_weights_for_sampler(name="final", ttl_seconds=7 * 86400).result().path
        log({"checkpoint": path, "seen": n})
        service.close("success")
        service = tinker.ServiceClient()
        sampler = service.create_sampling_client(model_path=path)
        sampler = sampler.result() if hasattr(sampler, "result") else sampler
        evaluate(sampler, ev, True, "trained/l90eval/direct", mean)
        evaluate(sampler, held, True, "trained/heldout_classic/direct", mean)
        evaluate(sampler, train[:60], True, "trained/train/direct", mean)
        evaluate(sampler, ev[:C["n_think"]], False, "trained/l90eval/think", mean)
    log({"done": True, "wall_s": round(time.time() - t0)})
    if service:
        service.close("success")


TOK = tokenizer_utils.get_tokenizer(H.TOKENIZER_MODEL)
RENDERER = renderers.get_renderer("tml_v0", TOK)
if __name__ == "__main__":
    main()
