"""Pass OpenAI chat-completions requests to Inkling 2 Mini on Tinker.

The harnesses are used unmodified; this only fixes the model name, fits max_tokens into the free tier's 64K
context, retries throttling, resamples tool calls whose JSON does not parse (Tinker returns those as plain text), and logs every request's token counts to usage.jsonl.
"""
import asyncio, json, os, sys, time

import httpx, uvicorn
from fastapi import FastAPI, Request, Response

URL = "https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1/chat/completions"
MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
MAX_NEW = 48000
log = open(sys.argv[2], "a", buffering=1)
app = FastAPI()
client = httpx.AsyncClient(timeout=1200, limits=httpx.Limits(max_connections=64))


@app.post("/{tag}/v1/chat/completions")
async def chat(tag: str, request: Request):
    body = await request.json()
    body["model"] = MODEL
    body.pop("max_completion_tokens", None)
    limit = min(body.get("max_tokens") or MAX_NEW, MAX_NEW)
    if not body.get("tools"):
        body.pop("tools", None)
    t = time.time()
    for attempt in range(8):
        body["max_tokens"] = limit
        try:
            r = await client.post(URL, json=body, headers={"Authorization": "Bearer " + os.environ["TINKER_API_KEY"]})
        except httpx.HTTPError as exc:
            r = Response(json.dumps({"error": {"message": repr(exc)}}), 502)
            r.text = r.body.decode()
        if r.status_code == 200:
            text = r.json()["choices"][0]["message"].get("content") or ""
            if "<|content_invoke_tool" in text and attempt < 4:
                print(tag, "resampling a malformed tool call:", text[-300:], flush=True)
                continue
            break
        print(tag, attempt, r.status_code, r.text[:400], flush=True)
        if r.status_code == 400 and limit > 1024:
            limit //= 2
        elif r.status_code in (408, 409, 422, 429) or r.status_code >= 500:
            await asyncio.sleep(min(60, 2 ** attempt))
        else:
            break
    row = {"tag": tag, "status": r.status_code, "s": round(time.time() - t, 1), "attempts": attempt + 1}
    if r.status_code == 200:
        d = r.json()
        u = d["usage"]
        row.update(prompt=u["prompt_tokens"], cached=(u.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
                   gen=u["completion_tokens"], finish=d["choices"][0]["finish_reason"])
    log.write(json.dumps(row) + "\n")
    return Response(r.text, r.status_code, media_type="application/json")


uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
