import json
import re

import numpy as np
from PIL import Image

import prompts as P

MODEL_TEXT = [200001, 200004]
SYSTEM = """You control a Franka Panda robot arm with a parallel gripper in a tabletop simulator.

{frames}

## TASK
Say where things are. The message gives the robot's state, its camera images and a list of object names. Reply with the position of each object's origin in the robot's base frame (the same frame as the tool point), in cm, as one fenced json block:

```json
{{"object name": [x, y, z]}}
```
""".format(frames=P.FRAMES.format(scale="").replace(P.WRIST_OLD, P.WRIST_NEW))


def display(name):
    return name.replace("_", " ")


def base_frame(extras):
    bp, br = np.array(extras["base_pos"]), np.array(extras["base_rot"])
    return {display(k): (br.T @ (np.array(v) - bp) * 100).round(1).tolist() for k, v in extras["objects_world"].items()}


def messages(state, av, wr, names, label=None):
    a, w = state["arm"], state["gripper"]["width"]
    text = (f"Tool point: x={a['x']:.1f} y={a['y']:.1f} z={a['z']:.1f} cm, yaw={a['yaw']:.2f} rad\nGripper: {w:.1f} cm wide\n"
            f"Objects: " + "; ".join(names))
    user = [{"type": "text", "text": text}, {"type": "text", "text": "[agentview]"},
            {"type": "image", "image": av.resize((1024, 1024), Image.BICUBIC)}, {"type": "text", "text": "[wrist]"}, {"type": "image", "image": wr}]
    m = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
    if label is not None:
        m.append({"role": "assistant", "content": [{"type": "text", "text": "```json\n" + json.dumps({n: label[n] for n in names}) + "\n```"}]})
    return m


def parse(text, names):
    blocks = re.findall(r"```json\s*(.*?)```", text, re.S) or re.findall(r"(\{.*\})", text, re.S)
    d = json.loads(blocks[-1])
    return {n: [float(v) for v in d[n][:3]] for n in names if n in d and len(d[n]) >= 3}


def estimate(tinker, renderer, tok, client, state, av, wr, names, temperature=1.0):
    p = renderer.build_generation_prompt(messages(state, av, wr, names), effort=0)
    p = tinker.ModelInput(chunks=[*p.chunks, tinker.types.EncodedTextChunk(tokens=MODEL_TEXT)])
    params = tinker.SamplingParams(max_tokens=40 + 30 * len(names), temperature=temperature, stop=renderer.get_stop_sequences())
    toks = list(client.sample(p, 1, params).result().sequences[0].tokens)
    return parse(tok.decode([t for t in toks if t < 200000]), names)
