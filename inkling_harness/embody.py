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
from PIL import Image
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.supervised.common import datum_from_model_input_weights

sys.path.insert(0, str(Path(__file__).parent))
import goal_reach as G  # noqa: E402
import harness as H  # noqa: E402
import prompts as P  # noqa: E402

C = json.loads((Path(__file__).parent / "embody.json").read_text())
C.pop("arms", None)
C.update(json.loads(os.environ.get("ARM") or "{}"))
OUT = Path(sys.argv[1])
FAKE = bool(os.environ.get("FAKE"))
MODEL_TEXT = [200001, 200004]
SUITES = ("libero_spatial", "libero_object", "libero_goal", "libero_10")
SCENES = {"train": [(s, t) for t in range(5) for s in SUITES], "heldout": [(s, t) for t in range(5, 10) for s in SUITES],
          "l90": [("libero_90", t) for t in (0, 9, 18, 27, 36, 47, 56, 66, 74, 85)]}
BOX = (15.0, 15.0, 12.0)

SYSTEM = """You control a Franka Panda robot arm with a parallel gripper in a tabletop simulator. Each turn you get the robot's state and its camera images, and you reply with one action.

{frames}

## TASK
The message shows GOAL images: the same scene from the same cameras, taken with the robot's tool point at a target position. Reply with the action that moves the tool point from where it is now to the target position. Only the tool point's position matters: keep the gripper and the yaw as they are.

{action}
""".format(frames=P.FRAMES.format(scale="").replace(P.WRIST_OLD, P.WRIST_NEW), action=P.ACTION_TEXT["delta_json"])

POOL = queue.Queue()


def sim(env, history, action):
    s = POOL.get()
    try:
        s.env_args, s.history = env, list(history)
        return s.call(action), list(s.history)
    finally:
        POOL.put(s)


def act(d):
    return {"arm": {"x": float(d[0]), "y": float(d[1]), "z": float(d[2]), "roll": 0, "pitch": 0, "yaw": 0}, "gripper": {"width": 0}}


def answer(d):
    a = act(np.round(np.asarray(d, dtype=float), 1) + 0.0)
    return "```json\n" + json.dumps(a) + "\n```"


def frame(env, r, hist):
    return {"env": env, "state": r["state"], "pos": G.xyz(r["state"]), "av": r["images"][0], "wr": r["images"][1], "hist": hist}


def make_frames(split, trials, per_group, seed):
    rng = random.Random(seed)
    jobs = []
    for suite, task in SCENES[split]:
        for trial in rng.sample(range(50), trials) if split == "train" else range(trials):
            env = {"suite": suite, "task_id": task, "trial_id": trial}
            jobs.append((env, None))
            for k in range(per_group - 1):
                sc = 0.3 if k % 2 else 1.0
                jobs.append((env, [sc * rng.uniform(-b, b) for b in BOX]))

    if split != "train" and C.get("star"):
        for env in [dict(e) for e in {json.dumps(j[0]): j[0] for j in jobs}.values()]:
            jobs += [(env, [C["star"] * (i == k) * sgn for i in range(3)], True) for k in range(3) for sgn in (1, -1)]

    def one(j):
        env, d = j[:2]
        try:
            r, hist = sim(env, [], None if d is None else act(d))
        except Exception as exc:
            print("frame failed", env, repr(exc)[:200], flush=True)
            return None
        if r["images"] is None or (d is not None and r["outcome"] != "reached"):
            return None
        return {**frame(env, r, hist), "star": len(j) > 2}

    with cf.ThreadPoolExecutor(C["sims"]) as ex:
        fs = [f for f in ex.map(one, jobs) if f is not None]
    groups = {}
    for f in fs:
        groups.setdefault(json.dumps(f["env"]), []).append(f)
    return list(groups.values())


def make_pairs(groups, n, seed, from_reset=False):
    rng = random.Random(seed)
    groups = [[f for f in g if not f.get("star")] for g in groups]
    allp = [(a, b) for g in groups for a in (g[:1] if from_reset else g) for b in g if a is not b
            and np.linalg.norm(a["pos"] - b["pos"]) > 1.0 and not (from_reset and a["hist"])]
    rng.shuffle(allp)
    return allp[:n]


def messages(a, b, label=None, refs=()):
    cams = C["cams"]
    user = []
    if refs:
        user.append({"type": "text", "text": "REFERENCE frames: the same scene from the same cameras, with the tool point at known positions."})
        for i, f in enumerate(refs):
            user.append({"type": "text", "text": f"Reference {i + 1}: tool point at x={f['pos'][0]:.1f} y={f['pos'][1]:.1f} z={f['pos'][2]:.1f} cm"})
            for cam, key, size in (("agentview", "av", 1024), ("wrist", "wr", 512)):
                if cam in cams:
                    user += [{"type": "text", "text": f"[reference {i + 1} {cam}]"}, {"type": "image", "image": f[key].resize((size, size), Image.BICUBIC)}]
    user.append({"type": "text", "text": "GOAL (the robot at the target position):"})
    for cam, key, size in (("agentview", "av", 1024), ("wrist", "wr", 512)):
        if cam in cams:
            user += [{"type": "text", "text": f"[goal {cam}]"}, {"type": "image", "image": b[key].resize((size, size), Image.BICUBIC)}]
    user.append({"type": "text", "text": "NOW:\n" + P.observation_text(G.CFG, a["state"], {}, None, None, "")[0]})
    for cam, key, size in (("agentview", "av", 1024), ("wrist", "wr", 512)):
        if cam in cams:
            user += [{"type": "text", "text": f"[{cam}]"}, {"type": "image", "image": a[key].resize((size, size), Image.BICUBIC)}]
    m = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
    if label is not None:
        m.append({"role": "assistant", "content": [{"type": "text", "text": answer(label)}]})
    return m


def ask(sampler, msgs, state, direct, oracle):
    if FAKE:
        return np.asarray(oracle) * 0.7 + 0.5, 0
    p = RENDERER.build_generation_prompt(msgs, effort=0 if direct else C["effort"])
    if direct:
        p = tinker.ModelInput(chunks=[*p.chunks, tinker.types.EncodedTextChunk(tokens=MODEL_TEXT)])
    params = tinker.SamplingParams(max_tokens=C.get("direct_tokens", 120) if direct else 8192, temperature=C["temperature"], stop=RENDERER.get_stop_sequences())
    for attempt in range(6):
        try:
            toks = list(sampler.sample(p, 1, params).result().sequences[0].tokens)
            break
        except Exception as exc:
            print("sample error", repr(exc)[:200], flush=True)
            time.sleep(min(60, 2 ** attempt))
    else:
        return None, 0
    if direct:
        texts = [TOK.decode([t for t in toks if t < 200000])]
    else:
        content = RENDERER.parse_response(toks)[0]["content"]
        parts = content if isinstance(content, list) else [{"type": "text", "text": content}]
        texts = ["".join(x.get("text", "") for x in parts if x.get("type") == "text"),
                 "".join(x.get("thinking", "") for x in parts if x.get("type") == "thinking")[-800:]]
    for text in texts:
        try:
            arm = H.parse_actions("delta_json", text, state, None, 1)[0]["arm"]
            return np.array([float(arm[k]) for k in "xyz"]), len(toks)
        except Exception:
            pass
    return None, len(toks)


def sampling(service, **kw):
    c = service.create_sampling_client(**kw)
    return c.result() if hasattr(c, "result") else c


def log(row, name="steps.jsonl"):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "a") as f:
        f.write(json.dumps(row) + "\n")
    if name == "steps.jsonl":
        print(json.dumps(row), flush=True)
        os.system(f"cd {OUT} && git add *.jsonl && git commit -qm 'embody progress' && (git push -q origin HEAD:{C['push']} || "
                  f"(git pull -q --rebase origin {C['push']} && git push -q origin HEAD:{C['push']}))") if C.get("push") and not FAKE else None


def score(true, pred):
    true, ok = np.array(true), np.array([p is not None for p in pred])
    pr = np.array([p if p is not None else np.zeros(3) for p in pred])
    err = true - pr
    out = {"n": len(true), "parse_fail": int((~ok).sum())}
    for i, ax in enumerate("xyz"):
        big = np.abs(true[:, i]) > 2
        out[f"sign_{ax}"] = round(float((np.sign(pr[big, i]) == np.sign(true[big, i])).mean()), 3)
        out[f"mae_{ax}"] = round(float(np.abs(err[:, i]).mean()), 2)
        out[f"gain_{ax}"] = round(float((pr[:, i] @ true[:, i]) / (true[:, i] @ true[:, i])), 3)
        out[f"corr_{ax}"] = round(float(np.corrcoef(pr[:, i], true[:, i])[0, 1]), 3) if pr[:, i].std() > 0 else 0.0
    d0, d1 = np.linalg.norm(true, axis=1), np.linalg.norm(err, axis=1)
    out.update(d_start=round(float(d0.mean()), 2), d_after=round(float(d1.mean()), 2), d_after_median=round(float(np.median(d1)), 2),
               closed=round(float((1 - d1 / d0).mean()), 3), within2=round(float((d1 < 2).mean()), 3))
    return out


def openloop(sampler, pairs, direct, name, refs=None):
    def one(ab):
        a, b = ab
        return ask(sampler, messages(a, b, refs=refs(a, b) if refs else ()), a["state"], direct, b["pos"] - a["pos"])

    with cf.ThreadPoolExecutor(C["streams"]) as ex:
        res = list(ex.map(one, pairs))
    true = [(b["pos"] - a["pos"]).tolist() for a, b in pairs]
    for (a, b), t, (p, n) in zip(pairs, true, res):
        log({"eval": name, "env": a["env"], "now": a["pos"].tolist(), "true": t, "pred": None if p is None else p.tolist(), "tok": n}, "openloop.jsonl")
    row = {"eval": name, "kind": "openloop", "direct": direct, **score(true, [p for p, _ in res]),
           "gen_tokens": int(np.mean([n for _, n in res]))}
    log(row)
    return row


def closedloop(sampler, pairs, direct, name):
    def one(ab):
        a, b = ab
        cur, hist, d, tok = a, [], [float(np.linalg.norm(b["pos"] - a["pos"]))], 0
        for k in range(C["moves"]):
            p, n = ask(sampler, messages(cur, b), cur["state"], direct, b["pos"] - cur["pos"])
            tok += n
            if p is not None and np.linalg.norm(p) > 0.05:
                try:
                    r, hist = sim(a["env"], hist, act(p))
                except Exception as exc:
                    print("closedloop sim failed", repr(exc)[:200], flush=True)
                    break
                if r["images"] is None:
                    break
                cur = frame(a["env"], r, hist)
            d.append(float(np.linalg.norm(b["pos"] - cur["pos"])))
        d += [d[-1]] * (C["moves"] + 1 - len(d))
        log({"eval": name, "env": a["env"], "goal": b["pos"].tolist(), "final": cur["pos"].tolist(), "d": d, "tok": tok}, "closedloop.jsonl")
        return d, tok

    with cf.ThreadPoolExecutor(C["streams"] if direct else 8) as ex:
        res = list(ex.map(one, pairs))
    d = np.array([r[0] for r in res])
    row = {"eval": name, "kind": "closedloop", "direct": direct, "n": len(d), "d_by_move": d.mean(0).round(2).tolist(),
           "d_median_by_move": np.median(d, 0).round(2).tolist(), "within2_by_move": (d < 2).mean(0).round(3).tolist(),
           "closed": round(float((1 - d[:, -1] / d[:, 0]).mean()), 3), "gen_tokens": int(np.mean([r[1] for r in res]))}
    log(row)
    return row


def reach(sampler, name):
    rng = random.Random(4242)
    eps = [{"suite": s, "task_id": t, "trial_id": 0, "dist": rng.choice([10, 15]), "dz_sign": 1 - 2 * (i % 2), "seed": rng.randrange(10 ** 9),
            "sample": j} for i, (s, t) in enumerate(SCENES["heldout"]) for j in range(C["reach_samples"])]
    m = H.Model.__new__(H.Model)
    m.tinker, m.tok, m.renderer, m.client = tinker, TOK, RENDERER, sampler

    def one(ie):
        i, ep = ie
        try:
            return G.run_episode(ep, OUT / f"reach_{name}" / f"{i:03d}", m)
        except Exception as exc:
            return {**ep, "end": f"crash: {exc!r}"[:300]}

    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(one, enumerate(eps)))
    for s in res:
        log({"eval": name, **s}, "reach.jsonl")
    ok = [s for s in res if "d_final" in s]
    gz = np.array([s["goal"][2] - s["start"][2] for s in ok])
    fz = np.array([s["final"][2] - s["start"][2] for s in ok])
    log({"eval": name, "kind": "reach", "n": len(ok), "success": sum(s["success"] for s in ok),
         "closed": round(float(np.mean([1 - s["d_final"] / s["d_start"] for s in ok])), 3),
         "d_final_median": float(np.median([s["d_final"] for s in ok])), "z_sign": round(float((fz * gz > 0).mean()), 3),
         "z_moved_abs_median": float(np.median(np.abs(fz))), "moves": float(np.mean([s["moves"] for s in ok])),
         "done": sum(s["end"] == "done" for s in ok), "gen_tokens": int(np.mean([s["gen_tokens"] for s in ok]))})


def icl(sampler, held, pairs):
    by = {json.dumps(g[0]["env"]): g for g in held}

    def pick(kind, k):
        def f(a, b):
            g = by[json.dumps(a["env"])]
            if kind == "star":
                return [x for x in g if x.get("star")]
            cand = [x for x in g if not x.get("star") and x is not a and x is not b]
            return random.Random(int(abs(b["pos"][0]) * 1000)).sample(cand, min(k, len(cand)))
        return f

    openloop(sampler, pairs, False, "icl/none")
    openloop(sampler, pairs, False, "icl/random2", pick("random", 2))
    openloop(sampler, pairs, False, "icl/random4", pick("random", 4))
    openloop(sampler, pairs, False, "icl/star6", pick("star", 6))


def probe(train, tests):
    def feats(fs):
        return np.array([np.concatenate([np.asarray(f[k].convert("L").resize((24, 24), Image.BILINEAR), dtype=np.float32).ravel() / 255
                                         for k in ("av", "wr")] + [[1.0]]) for f in fs])

    X, Y = feats([f for g in train for f in g]), np.array([f["pos"] for g in train for f in g])
    for lam in (1.0, 10.0, 100.0):
        W = np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)
        for name, groups in tests.items():
            fs = [f for g in groups for f in g if not f.get("star")]
            pred, true = feats(fs) @ W, np.array([f["pos"] for f in fs])
            log({"probe": "ridge on 24x24 gray agentview+wrist -> tool xyz", "lambda": lam, "test": name, "n_train": len(X), "n": len(fs),
                 "mae_xyz": np.abs(pred - true).mean(0).round(2).tolist(), "mae_predict_mean": np.abs(true - Y.mean(0)).mean(0).round(2).tolist(),
                 "corr_xyz": [round(float(np.corrcoef(pred[:, i], true[:, i])[0, 1]), 3) for i in range(3)]})


def evaluate(sampler, name, sets, full):
    openloop(sampler, sets["heldout"], True, f"{name}/heldout/direct")
    if not full:
        return
    openloop(sampler, sets["l90"], True, f"{name}/l90/direct")
    openloop(sampler, sets["train_eval"], True, f"{name}/train/direct")
    if C["think_evals"]:
        openloop(sampler, sets["heldout"][:C["n_think"]], False, f"{name}/heldout/think")
    closedloop(sampler, sets["closed"], True, f"{name}/heldout/direct")
    if C["think_evals"]:
        closedloop(sampler, sets["closed"][:C["n_think_closed"]], False, f"{name}/heldout/think")


def main():
    log({"config": C, "model": H.MODEL})
    for i in range(C["sims"]):
        POOL.put(H.Sim({}, OUT / f"sim_log{i}"))
    t0 = time.time()
    held = make_frames("heldout", 1, C["eval_frames"], 1)
    l90 = make_frames("l90", 1, C["eval_frames"], 2)
    train = make_frames("train", C["trials"], C["frames"], 3 + C["seed"]) if C["n_train"] else []
    log({"frames": {"heldout": sum(map(len, held)), "l90": sum(map(len, l90)), "train": sum(map(len, train))}, "gen_s": round(time.time() - t0)})
    pairs = make_pairs(train, C["n_train"], C["seed"])
    sets = {"heldout": make_pairs(held, C["n_eval"], 11), "l90": make_pairs(l90, C["n_eval"] // 2, 12),
            "train_eval": pairs[:C["n_eval"] // 2] or make_pairs(held, 4, 13), "closed": make_pairs(held, C["n_closed"], 14, from_reset=True)}
    labels = [b["pos"] - a["pos"] for a, b in pairs]
    if C.get("shuffle"):
        random.Random(5).shuffle(labels)
    service = None if FAKE else tinker.ServiceClient()
    sampler = None if FAKE else sampling(service, base_model=H.MODEL)
    if C.get("probe"):
        probe(train, {"heldout": held, "l90": l90})
    if C.get("icl"):
        icl(sampler, held, sets["closed"])
    if C.get("probe") or C.get("icl"):
        log({"done": True})
        return
    evaluate(sampler, "base", sets, C["eval_base"])
    if C["eval_base"] and C["reach_samples"]:
        reach(sampler, "base")
    if pairs and not FAKE:
        t = time.time()
        log({"trainer": "requested"})
        for attempt in range(20):
            try:
                trainer = service.create_lora_training_client(base_model=H.MODEL, rank=C["rank"]).result(timeout=300)
                break
            except Exception as exc:
                log({"trainer": "retry", "error": repr(exc)[:200]})
        log({"trainer": "ready", "waited_s": round(time.time() - t)})

    def datum(i):
        mi, w = RENDERER.build_supervised_example(messages(*pairs[i], label=labels[i]), effort=0)
        return datum_from_model_input_weights(mi, w)

    n, B, seen = len(pairs) * C["epochs"], C["batch"], 0
    order = [i for e in range(C["epochs"]) for i in random.Random(e).sample(range(len(pairs)), len(pairs))]
    evals = {int(n * f) // B * B for f in C["eval_at"]}
    for s in range(0, n, B):
        t = time.time()
        with cf.ThreadPoolExecutor(4) as ex:
            batch = list(ex.map(datum, order[s:s + B]))
        if FAKE:
            print("batch", len(batch), batch[0].model_input.length, round(time.time() - t, 1))
            break
        fbs = [trainer.forward_backward([d], loss_fn="cross_entropy") for d in batch]
        op = trainer.optim_step(tinker.AdamParams(learning_rate=C["lr"] * (1 - s / n if C["decay"] else 1), beta1=0.9, beta2=0.95, eps=1e-8))
        ms = [f.result(timeout=18000).metrics for f in fbs]
        m = {"loss:sum": sum(x.get("loss:sum", 0) for x in ms)}
        op.result()
        seen = s + len(batch)
        wsum = sum(float(np.sum(d.loss_fn_inputs["weights"].data)) for d in batch)
        log({"train": seen, "loss": round(m.get("loss:sum", 0) / max(1.0, wsum), 4), "tokens": sum(d.model_input.length for d in batch),
             "s": round(time.time() - t, 1)}, "train.jsonl")
        if (s // B) % 10 == 0:
            log({"progress": seen, "of": n, "loss": round(m.get("loss:sum", 0) / max(1.0, wsum), 4), "s_per_batch": round(time.time() - t, 1)})
        if seen in evals and seen < n:
            sampler = trainer.save_weights_and_get_sampling_client().result()
            evaluate(sampler, f"n{seen}", sets, False)
    if n and not FAKE:
        path = trainer.save_weights_for_sampler(name="final", ttl_seconds=7 * 86400).result().path
        log({"checkpoint": path, "seen": seen})
        service.close("success")
        service = tinker.ServiceClient()
        sampler = sampling(service, model_path=path)
        evaluate(sampler, "trained", sets, True)
    while not POOL.empty():
        POOL.get().close()
    if n and C["reach_samples"] and not FAKE:
        reach(sampler, "trained")
    log({"done": True, "wall_s": round(time.time() - t0)})
    if service:
        service.close("success")


TOK = tokenizer_utils.get_tokenizer(H.TOKENIZER_MODEL)
RENDERER = renderers.get_renderer("tml_v0", TOK)
if __name__ == "__main__":
    main()
