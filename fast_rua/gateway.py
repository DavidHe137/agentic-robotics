import json
import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import tinker
from conv import R, to_messages

port, path, effort = int(sys.argv[1]), sys.argv[2], float(sys.argv[3])
service = tinker.ServiceClient()
sampler = service.create_sampling_client(**({"model_path": path} if path.startswith("tinker://") else {"base_model": path}))


def reply(body):
    msgs = to_messages(body["messages"], body["tools"])
    prompt = R.build_generation_prompt(msgs, effort=effort)
    params = tinker.SamplingParams(max_tokens=min(body.get("max_tokens") or 8192, 65000 - prompt.length), temperature=1.0, stop=R.get_stop_sequences())
    res = sampler.sample(prompt, 1, params).result(timeout=600)
    toks = list(res.sequences[0].tokens)
    msg, _ = R.parse_response(toks)
    c = msg["content"]
    text = c if isinstance(c, str) else "".join(p.get("text", "") for p in c if p["type"] == "text")
    think = "" if isinstance(c, str) else "".join(p.get("thinking", "") for p in c if p["type"] == "thinking")
    calls = [{"id": f"call_{len(msgs)}_{i}", "type": "function", "function": {"name": t.function.name, "arguments": t.function.arguments}}
             for i, t in enumerate(msg.get("tool_calls") or [])]
    return {"choices": [{"message": {"role": "assistant", "content": text, "reasoning": think or None, "tool_calls": calls},
                         "finish_reason": "tool_calls" if calls else "stop"}],
            "usage": {"prompt_tokens": prompt.length, "completion_tokens": len(toks), "total_tokens": prompt.length + len(toks),
                      "prompt_tokens_details": {"cached_tokens": int(res.prompt_cache_hit_tokens or 0)}}}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        t0 = time.time()
        try:
            status, out = 200, reply(body)
            print(out["usage"], round(time.time() - t0, 1), flush=True)
        except Exception as exc:
            status, out = 500, {"error": repr(exc)[:500]}
            print("ERROR", repr(exc)[:500], flush=True)
        data = json.dumps(out).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
try:
    print("ready", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
finally:
    service.close("success")
