"""Train Inkling on the moves of successful episodes, with the thinking removed."""
import argparse
import json
import random
import time
from pathlib import Path

import tinker
from PIL import Image
from tml_renderers import renderers
from tml_renderers.chat import MessageList
from tml_renderers.tinker import token_spans_to_tinker_model_input

from agent import ANSWER_START, EFFORT, MODEL, answer_frame, system_message, user_message

RANK = 32
LEARNING_RATE = 2e-4
BATCH = 16
MAX_LENGTH = 32768
TIMEOUT = 5 * 3600
EXPIRY = 14 * 24 * 3600


def example(folder, renderer):
    """Return one episode as a training example. Only the tokens that the model must generate have weight."""
    record = json.loads((folder / "episode.json").read_text())
    start, end = answer_frame(renderer.tokenizer)
    messages = system_message(record["system"])
    prompts, replies = [], []
    for number, turn in enumerate(record["turns"], 1):
        images = [Image.open(folder / f"{number}_{name}.jpg") for name in ["front", "wrist"]]
        messages += user_message(images, turn["observation"])
        prompts.append(token_spans_to_tinker_model_input(renderer.render_for_completion(messages)[0]))
        action = turn["answer"].strip().rpartition("\n")[2]
        if not action.startswith(ANSWER_START):
            return None
        replies.append(renderer.tokenizer.encode_ordinary(action.removeprefix(ANSWER_START)))
        messages += MessageList.from_openai_chat_dicts([{"role": "assistant", "content": action}]).messages

    full = prompts[-1].append(tinker.EncodedTextChunk(tokens=start + replies[-1] + end[:1]))
    targets = [token for chunk in full.chunks for token in (chunk.tokens if hasattr(chunk, "tokens") else [0] * chunk.length)]
    weights = [0.0] * len(targets)
    for prompt, reply in zip(prompts, replies):
        first = prompt.length + len(start)
        last = first + len(reply) + 1
        assert targets[first:last] == reply + end[:1]
        weights[first:last] = [1.0] * (last - first)
    text = full.chunks[-1].tokens[:-1]
    inputs = tinker.ModelInput(chunks=[*full.chunks[:-1], tinker.EncodedTextChunk(tokens=text)])
    return tinker.Datum(model_input=inputs, loss_fn_inputs={"target_tokens": targets[1:], "weights": weights[1:]})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--steps", type=int, default=100)
    args = parser.parse_args()
    renderer = renderers.Inkling2(EFFORT)
    folders = sorted(path.parent for path in args.data.glob("**/episode.json") if json.loads(path.read_text())["success"])
    examples = [example(folder, renderer) for folder in folders]
    examples = [e for e in examples if e and e.model_input.length <= MAX_LENGTH]
    print(f"{len(examples)} examples from {len(folders)} successful episodes, {sum(e.model_input.length for e in examples):,} tokens", flush=True)

    service = tinker.ServiceClient()
    trainer = service.create_lora_training_client(base_model=MODEL, rank=RANK, seed=0).result(timeout=TIMEOUT)
    adam = tinker.AdamParams(learning_rate=LEARNING_RATE, beta1=0.9, beta2=0.95, eps=1e-8)
    order = []
    args.out.mkdir(parents=True)
    with open(args.out / "loss.jsonl", "w") as file:
        for step in range(1, args.steps + 1):
            start = time.time()
            if len(order) < BATCH:
                order = random.Random(step).sample(range(len(examples)), len(examples))
            batch, order = [examples[i] for i in order[:BATCH]], order[BATCH:]
            passes = [trainer.forward_backward([e], loss_fn="cross_entropy") for e in batch]
            update = trainer.optim_step(adam)
            loss = sum(p.result(timeout=TIMEOUT).metrics["loss:sum"] for p in passes)
            update.result(timeout=TIMEOUT)
            count = sum(sum(e.loss_fn_inputs["weights"].tolist()) for e in batch)
            line = {"step": step, "loss": loss / count, "seconds": round(time.time() - start, 1)}
            print(json.dumps(line), file=file, flush=True)
            print(line, flush=True)
    path = trainer.save_weights_for_sampler(name="no-thinking", ttl_seconds=EXPIRY).result(timeout=TIMEOUT).path
    (args.out / "checkpoint.txt").write_text(path)
    print(path)
    service.close("success")


if __name__ == "__main__":
    main()
