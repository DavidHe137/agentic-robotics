import sys, time, tinker
MODEL_ARG = sys.argv[2:]
sys.argv = [sys.argv[0], sys.argv[1]] + MODEL_ARG[:0]
import run
svc = tinker.ServiceClient()
try:
    cps = tinker.RestClient().list_user_checkpoints().result()
    print("checkpoints", len(getattr(cps, "checkpoints", cps) or []), str(cps)[:300], flush=True)
except Exception as e:
    print("checkpoints ERR", repr(e)[:300], flush=True)
tr = svc.create_lora_training_client(base_model=sys.argv[2] if len(sys.argv) > 2 else run.C["model"], rank=32).result()
print("trainer", type(tr).__name__, flush=True)
toks = run.TOK.encode("The cube is red. The cube is red.", add_special_tokens=False)
d0 = tinker.Datum(model_input=tinker.ModelInput.from_ints(toks[:-1]),
                  loss_fn_inputs={"target_tokens": toks[1:], "weights": [1.0] * (len(toks) - 1)})
for name, data in [("text", [d0])]:
    t = time.time()
    try:
        print(name, tr.forward_backward(data, loss_fn="cross_entropy").result(timeout=240).metrics, round(time.time() - t), flush=True)
    except Exception as e:
        print(name, "ERR", repr(e)[:500], round(time.time() - t), flush=True)
res = run.run(None, [1000, 1001], "d", expert=True, write=False)
data = [d for st, turns, _ in res for d in run.to_data(turns, 1.0, sft=True)]
print("datum", data[0].model_input.length, [type(c).__name__ for c in data[0].model_input.chunks][:8], flush=True)
for name, dd in [("img1", data[:1]), ("img2", data)]:
    t = time.time()
    try:
        print(name, tr.forward_backward(dd, loss_fn="cross_entropy").result(timeout=300).metrics, round(time.time() - t), flush=True)
    except Exception as e:
        print(name, "ERR", repr(e)[:500], round(time.time() - t), flush=True)
t = time.time()
try:
    print("optim", tr.optim_step(tinker.AdamParams(learning_rate=1e-4)).result(timeout=300), round(time.time() - t), flush=True)
except Exception as e:
    print("optim ERR", repr(e)[:500], flush=True)
svc.close("success")
