# SDPO on robosuite PickPlaceMilk: the self-teacher ignores hindsight, and success collapses (2026-12-19)

**Result:** SDPO (self-distillation from a feedback-conditioned copy of the policy) took the Milk SFT checkpoint from 35/50 to 15/50 with simulator hindsight, and from 34/50 to 0/50 with a successful sibling's moves as hindsight, after 10 steps. Plain GRPO from the same checkpoint, with the same rollout settings, scored 29/50 at step 10. The cause is visible before training. Given the hindsight, the teacher proposes almost the same grasp as the student, so distilling failed episodes amounts to SFT on the model's own failures. Tinker cost was $0 (free tier).

## Setup

- **Start:** the Milk SFT checkpoint `tinker://2045d625-5293-5678-a66e-f435526c473f:train:0/weights/sft` (SFT on noisy scripted demos, from the Lift thread; 34-35/50 on the dev seeds here). Its interface and env come from `code/lift/`: front and wrist images at 256 px, tool point and gripper state, one JSON delta action per turn, 12 actions at most.
- **Rollouts (same as the GRPO control, run 50473314710):** each step has 4 start positions × 8 episodes (seeds 2000-2099), at temperature 1.0. Each run has 20 steps, with evals on seeds 0-49 at steps 0, 10 and 20.
- **Teacher:** the frozen starting checkpoint. The paper reports that a frozen teacher is about as good as an EMA or trust-region one, and that an unregularized moving teacher diverges.
- **What is distilled:** failed episodes only, following SRPO's finding that distilling successes drives SDPO's late collapse. The teacher rescores the whole multi-turn episode with the hindsight appended to the system prompt. The student is trained toward the teacher's top-20 next-token distribution on every action token, with cross-entropy and soft targets, as in tinker-cookbook's `distillation/sdft.py`. lr 1e-4, LoRA 32.
- **Hindsight, sim arm:** where the carton started, where the target compartment is, the x/y offset from the carton at each grasp, whether each grasp held, and where the carton ended. Example: "Action 2 closed the gripper with the tool point at x=8.2 y=-20.5 z=12.6 while the object's center was at x=11.8 y=-19.7 z=8.1, an offset of dx=3.6 dy=0.8 cm; it grasped nothing."
- **Hindsight, sibling arm:** the action list of a successful episode from the same start, with the tool point after each action. It uses no privileged state. If every episode in a group failed, that group is skipped.
- **Teacher probe (every step):** on up to 16 failed episodes, the teacher, given the hindsight, samples an action at the first grasp turn. The probe compares how far from the carton's center each grasp would close, the student's actual grasp against the teacher's.

## Results

| arm | eval at step 0 | eval at step 10 | training success, steps 0-9 | teacher grasp closer than student's (probe) | teacher entropy (nats per token) |
|---|---|---|---|---|---|
| GRPO (control, run 50473314710) | 34/50 | 29/50 (24/50 at step 20) | 66, 69, 63, 72, 53, 44, 53, 66, 66, 66% | - | - |
| SDPO, sim hindsight | 35/50 | **15/50** | 78, 50, 31, 41, 19, 13, 22, 38, 53, 22% | 38 of 71 grasps (steps 0-4), mean miss 4.3 vs 4.5 cm | 0.06-0.08 |
| SDPO, sibling hindsight | 34/50 | **0/50** | 66, 47, 19, 13, 6, 16, 9, 9, 3, 6% | 18 of 59 grasps (steps 0-4), mean miss 4.7 vs 4.7 cm | 0.05-0.09 |

- **The teacher does not use the hindsight.** Told "the grasp closed 3.6 cm off in x", the teacher usually proposes the student's own move to within 0.1-0.3 cm. In the sim arm its grasp lands closer than the student's about half the time, which is chance. Its entropy is about 0.06 nats per token: the model is near-deterministic, which fits, but does not show, that it ignores the new text. In the sibling arm the teacher's grasp is closer only 18 of 59 times, below chance, even though it sees a successful grasp's tool point. My reading, not tested: SFT on bare action lines (no thinking, no text use) wore away the model's ability to condition on extra context.
- **So the update is self-imitation of failures.** With a teacher close to the student, distilling only failed episodes amounts to SFT on the model's own failed trajectories. Every failure, in both arms and in the control, is the same loop: close on air, open, lift, re-grasp at about the same spot. Failures look the same in all three arms (34/35, 49/50 and 21/21 at step 10 made three or more grasp attempts); SDPO simply fails more often. GRPO also declines (34 → 29 → 24/50), so this compares a collapse with a slow decline, not with a working baseline. Untested guess: Adam, which rescales small, noisy gradients to full-size steps, makes this worse.
- **n=50 per eval.** The drops (35 → 15 and 34 → 0) are far outside the noise between evals of one checkpoint (35 vs 34/50 here; 148 vs 137/200 in the DAgger thread). Each arm ran once.
- **Steps 10-20 still ran,** since the GitHub token here cannot cancel a workflow run. Their step-20 evals are on `exp/sdpo-log`.

## What this says about SDPO for us

- **SDPO needs a policy that improves when given feedback in context.** Check that before training. The probe is cheap: sample the feedback-conditioned teacher on failed states and compare its action with the student's. Here it failed from the first steps (0-4), before training had cost anything.
- **Precision is not the issue here.** The misses (3-4 cm) were stated in the text, yet the teacher moved its grasp only 0.1-0.3 cm.
- **Which teacher could read context:** the base model with thinking may read hindsight (untested) but acts badly (0/50 zero-shot on PickPlaceCan, a sibling task). A policy SFT'd to think briefly before acting might keep its ability to read text. Either is a new experiment, not a tweak to this one.

## Files

- `run.py`: `code/lift/run.py` plus `algo=sdpo`, `feedback=sim|sib`, `topk` and `probe`. It imports the env from `../lift/env.py`.
- `sdpo.yml`: the Actions workflow (branch `exp/sdpo`, logs on `exp/sdpo-log`, run 50514364384).
- **Reproduce the sim arm:** `jobs.json`, job `milk-sdpo-sim`: `load=tinker://2045d625-5293-5678-a66e-f435526c473f:train:0/weights/sft algo=sdpo feedback=sim rl_steps=20 max_actions=12 eval_every=10 lr=1e-4`, with `task=PickPlaceMilk`.

## Sources

- SDPO: Hübotter et al., "Reinforcement Learning via Self-Distillation", https://arxiv.org/abs/2601.20802
- SRPO (distill failures only, entropy weighting): https://arxiv.org/html/2604.02288
- Forgetting and drift in on-policy self-distillation: https://huggingface.co/papers/2607.01763
