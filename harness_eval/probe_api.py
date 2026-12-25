import base64, io, json, os, sys, time
import httpx, tinker
from PIL import Image

URL = "https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1/chat/completions"
FREE = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
KEY = os.environ["TINKER_API_KEY"]
TOOLS = [{"type": "function", "function": {"name": "move", "description": "Move the gripper.", "parameters": {
    "type": "object", "properties": {"x": {"type": "number"}, "y": {"type": "number"}}, "required": ["x", "y"]}}}]

def png(color):
    buf = io.BytesIO()
    Image.new("RGB", (256, 256), color).save(buf, "WEBP", lossless=True)
    return {"type": "image_url", "image_url": {"url": "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()}}

def call(tag, model, messages, **kw):
    t = time.time()
    r = httpx.post(URL, headers={"Authorization": f"Bearer {KEY}"}, timeout=120,
                   json={"model": model, "messages": messages, "tools": TOOLS, "max_tokens": 1500, "reasoning_effort": "low", **kw})
    print(f"== {tag} {r.status_code} {time.time() - t:.1f}s {r.text[:1500]}", flush=True)
    return r

ask = [{"role": "system", "content": "You control a robot."},
       {"role": "user", "content": [{"type": "text", "text": "What color is this? Then call move with x=0.1, y=0.2."}, png("red")]}]
call("base name", FREE, ask)
service = tinker.ServiceClient()
t = time.time()
trainer = service.create_lora_training_client(base_model=FREE, rank=8)
path = trainer.save_weights_for_sampler(name="untrained").result(timeout=240).path
print("checkpoint", path.split("/")[0], f"{time.time() - t:.1f}s", flush=True)
r = call("checkpoint", path, ask)
if r.status_code == 200 and r.json()["choices"][0]["message"].get("tool_calls"):
    m = r.json()["choices"][0]["message"]
    reply = {k: m.get(k) for k in ("role", "content", "reasoning_content", "tool_calls")}
    c = m["tool_calls"][0]["id"]
    call("image in tool", path, ask + [reply, {"role": "tool", "tool_call_id": c, "content": [{"type": "text", "text": "moved; new view:"}, png("blue")]}, {"role": "user", "content": "What color is the new view?"}])
    call("image in user", path, ask + [reply, {"role": "tool", "tool_call_id": c, "content": "moved"}, {"role": "user", "content": [{"type": "text", "text": "New view. What color is it?"}, png("green")]}])
    call("too many tokens", path, ask, max_tokens=65536)
service.close("success")
