import concurrent.futures as cf
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import tinker
from PIL import Image
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.rl.data_processing import _flat_ob_to_model_input, _flatten_chunks

from scenes import FRONT, WRIST, Scene

C = {"seeds": "20000:20050", "load": "", "model": "thinkingmachines/Inkling-2-Mini:peft:65536:free", "samples": 8, "effort": 0.5, "parallel": 100, "shift": 5.0}
SYSTEM = """You control a Franka robot arm with a parallel gripper. Task: pick up the red cube and lift it.
Each turn you see two camera images (first the front camera, then the wrist camera) and the gripper's tool point in cm, where z is the height above the table.
Axes: +x points toward the front camera (down in the front image), +y points to the right in the front image, +z points up.
Reply with one JSON action on the last line: {"dx": cm, "dy": cm, "dz": cm, "gripper": "open" or "close"}. The arm moves by (dx, dy, dz), then sets the gripper.
The episode ends when the task is done, or after 8 actions."""
END = 200006


def text(s, k, dx=0.0, dy=0.0):
    return f"Action {k}. Tool point: x={round(s['x'] + dx, 1)} y={round(s['y'] + dy, 1)} z={s['z']} cm. Gripper {s['gripper']}, width {s['width']} cm."


def user(images, t):
    return {"role": "user", "content": [{"type": "image", "image": im} for im in images] + [{"type": "text", "text": t}]}


def views(s):
    return [s.image(FRONT, 256), s.image(WRIST, 256)]


def moved_cube(s, d):
    sim, joint = s.lift.env.sim, s.lift.env.cube.joints[0]
    q = sim.data.get_joint_qpos(joint).copy()
    sim.data.set_joint_qpos(joint, np.concatenate([q[:3] + np.array(d) / 100, q[3:]]))
    sim.forward()
    out = views(s)
    sim.data.set_joint_qpos(joint, q)
    sim.forward()
    return out


def arms(s, k):
    st, im, h = s.lift.state(), views(s), C["shift"]
    gray = Image.new("RGB", (256, 256), (128, 128, 128))
    yield "control", im, text(st, k)
    yield "text x+5", im, text(st, k, dx=h)
    yield "text y+5", im, text(st, k, dy=h)
    yield "no state", im, f"Action {k}."
    yield "cube x+5 in images", moved_cube(s, [h, 0, 0]), text(st, k)
    yield "cube y+5 in images", moved_cube(s, [0, h, 0]), text(st, k)
    cam = s.lift.env.sim.model.camera_name2id(FRONT)
    s.lift.env.sim.model.cam_pos[cam][1] += h / 100
    s.lift.env.sim.forward()
    yield "camera y+5", views(s), text(st, k)
    s.lift.env.sim.model.cam_pos[cam][1] -= h / 100
    s.lift.env.sim.forward()
    yield "front blank", [gray, im[1]], text(st, k)
    yield "wrist blank", [im[0], gray], text(st, k)
    yield "both blank", [gray, gray], text(st, k)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(C))
    tok = tokenizer_utils.get_tokenizer("thinkingmachines/Inkling-2-Mini")
    renderer = renderers.get_renderer("tml_v0", tok)
    service = tinker.ServiceClient()
    sampler = service.create_sampling_client(model_path=C["load"]) if C["load"] else service.create_sampling_client(base_model=C["model"])
    params = tinker.SamplingParams(max_tokens=8192, temperature=1.0, stop=renderer.get_stop_sequences())
    action = lambda a: [200001, 200008, 200010, 200001, 200004] + tok.encode(json.dumps(a), add_special_tokens=False) + [200010, END]

    def parse(tokens):
        content = renderer.parse_response(list(tokens))[0]["content"]
        parts = [{"text": content}] if isinstance(content, str) else content
        for t in ("".join(c.get("text", "") for c in parts), "".join(c.get("thinking", "") for c in parts)[-400:]):
            for m in reversed(re.findall(r"\{[^{}]*\}", t)):
                try:
                    a = json.loads(m)
                    return [float(a["dx"]), float(a["dy"]), float(a["dz"]), a.get("gripper")]
                except (ValueError, KeyError, TypeError):
                    continue
        return None

    def ask(row, prompt):
        expert = action(row["expert"])
        full = tinker.ModelInput(chunks=list(prompt.chunks) + [tinker.EncodedTextChunk(tokens=expert)])
        for attempt in range(6):
            try:
                lp = sampler.compute_logprobs(full).result(timeout=600)[-len(expert):]
                seqs = sampler.sample(prompt, C["samples"], params).result(timeout=600).sequences
                return row | {"logprob": sum(lp), "preds": [parse(q.tokens) for q in seqs], "gen_tokens": float(np.mean([len(q.tokens) for q in seqs]))}
            except Exception as exc:
                print("sample error", repr(exc)[:200], flush=True)
                time.sleep(2 ** attempt)
        return row | {"preds": []}

    s = Scene()
    a, b = map(int, C["seeds"].split(":"))
    with cf.ThreadPoolExecutor(C["parallel"]) as pool, open(out / "attribution.jsonl", "w") as f:
        futures = []
        for seed in range(a, b):
            rng = np.random.default_rng([seed, 2])
            s.reset(seed)
            system, first = {"role": "system", "content": SYSTEM}, None
            for turn in (1, 2):
                if turn == 2:
                    e = s.lift.expert()
                    e = e | {"dx": round(e["dx"] + rng.normal(0, 4), 1), "dy": round(e["dy"] + rng.normal(0, 4), 1)}
                    first = (user(views(s), text(s.lift.state(), 1)), e)
                    s.lift.step(e)
                expert = s.lift.expert()
                for arm, images, t in arms(s, turn):
                    if turn == 1:
                        prompt = renderer.build_generation_prompt([system, user(images, t)], effort=C["effort"])
                    else:
                        p = renderer.build_generation_prompt([system, first[0]], effort=C["effort"])
                        msgs = [system, first[0], {"role": "assistant", "content": json.dumps(first[1])}, user(images, t)]
                        new = _flatten_chunks(renderer.build_generation_prompt(msgs, effort=C["effort"]).chunks)
                        ends = [i for i, x in enumerate(new) if x == END]
                        prompt = _flat_ob_to_model_input(_flatten_chunks(p.chunks) + action(first[1]) + new[ends[0] + 1:])
                    futures.append(pool.submit(ask, {"seed": seed, "turn": turn, "arm": arm, "expert": expert, "state": s.lift.state(), "cube": s.cm(s.pos())}, prompt))
        for fut in futures:
            f.write(json.dumps(fut.result()) + "\n")
    service.close("success")


if __name__ == "__main__":
    C.update({k: type(C[k])(v) for k, v in (a.split("=", 1) for a in sys.argv[2:])})
    main()
