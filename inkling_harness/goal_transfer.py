import concurrent.futures as cf
import json
import sys
from pathlib import Path

import tinker

sys.path.insert(0, str(Path(__file__).parent))
import harness  # noqa: E402
import variants  # noqa: E402

C = json.loads((Path(__file__).parent / "goal_transfer.json").read_text())


def main(model_name, index, out):
    eps = [(t, j) for t in C["tasks"] for j in range(C["samples"])]
    mine = eps[index::C["chunks"]]
    service = tinker.ServiceClient()
    path = C["models"][model_name]
    client = service.create_sampling_client(model_path=path) if path else service.create_sampling_client(base_model=harness.MODEL)
    client = client.result() if hasattr(client, "result") else client
    m = harness.Model.__new__(harness.Model)
    m.tinker, m.service, m.client = tinker, service, client
    if C.get("localizers", {}).get(model_name):
        m.loc_client = service.create_sampling_client(model_path=C["localizers"][model_name])
        m.loc_client = m.loc_client.result() if hasattr(m.loc_client, "result") else m.loc_client
    from tinker_cookbook import renderers, tokenizer_utils
    m.tok = tokenizer_utils.get_tokenizer(harness.TOKENIZER_MODEL)
    m.renderer = renderers.get_renderer("tml_v0", m.tok)
    cfg = {**variants.get(C.get("variants", {}).get(model_name, C["variant"])), "save_frames": False}
    out = Path(out)

    def one(ep):
        t, j = ep
        env = {"suite": C["suite"], "task_id": t, "trial_id": 0}
        try:
            s = harness.run_episode(cfg, env, out / f"{model_name}_t{t}_s{j}", model=m)
        except Exception as exc:
            s = {"env": env, "success": False, "end_reason": f"crash: {exc!r}"[:300]}
        return {**s, "model": model_name, "sample": j}

    out.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(len(mine)) as ex, open(out / "results.jsonl", "w") as f:
        for r in ex.map(one, mine):
            f.write(json.dumps(r) + "\n")
            f.flush()
    m.close()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
