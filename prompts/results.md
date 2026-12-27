| Task | Prompt | Model | Succeeded | Tokens per episode | Code | Notes |
|---|---|---|---|---|---|---|
| Lift | facts | Inkling 2 Mini | 95/100 | 4,783 | 1ff4d58 | Limited to 8 actions, and the prompt said so |
| Lift | facts | Inkling 2 Mini | 98/100 | 4,847 | 005b9a0 | No action limit, PNG images |
| Lift | minimal | Inkling 2 Mini | 1/100 | 14,917 | 32d43e0 | No action limit, JPEG images |
| Lift | axes | Inkling 2 Mini | 17/100 | 11,540 | 32d43e0 | No action limit, JPEG images |
| Lift | not_done | Inkling 2 Mini | 16/100 | 13,978 | 73d8baf | No action limit, JPEG images |
| Lift | height | Inkling 2 Mini | 34/100 | 12,900 | de0d574 | No action limit, JPEG images |
| Lift | camera | Inkling 2 Mini | 28/100 | 13,272 | 39a6f75 | No action limit, JPEG images |
| Lift | camera_height | Inkling 2 Mini | 82/100 | 6,384 | ffc22ce | No action limit, JPEG images |
| Lift | robosuite | Inkling 2 Mini | 92/100 | 6,267 | 55d799b | 10/10 on seeds 0 to 9 |
| Lift | robosuite | Inkling 2 Mini | 91/100 | 6,076 | 194ee73 | Prompt says where the camera height is measured from; 10/10 on seeds 0 to 9 |
| Lift | robosuite | Inkling 2 Mini | 10/10 | 5,187 | 95a726b | Replies of up to 16,384 tokens |
| Lift | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| Stack | robosuite | Inkling 2 Mini | 74/100 | 13,530 | 55d799b | 7/10 on seeds 0 to 9 |
| Stack | robosuite | Inkling 2 Mini | 68/100 | 15,225 | 194ee73 | Prompt says where the camera height is measured from; 7/10 on seeds 0 to 9 |
| Stack | robosuite | Inkling 2 Mini | 8/10 | 12,418 | 95a726b | Replies of up to 16,384 tokens |
| Stack | no_calculation | Inkling 2 Mini | 51/100 | 16,240 | bf38f40 | 5/10 on seeds 0 to 9 |
| Stack | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| NutAssemblyRound | robosuite | Inkling 2 Mini | 3/100 | 24,316 | 55d799b | 0/10 on seeds 0 to 9 |
| NutAssemblyRound | robosuite | Inkling 2 Mini | 4/100 | 22,125 | 194ee73 | Prompt says where the camera height is measured from; 0/10 on seeds 0 to 9 |
| NutAssemblyRound | named_part | Inkling 2 Mini | 10/100 | 18,034 | befb178 | 1/10 on seeds 0 to 9 |
| NutAssemblyRound | robosuite | Inkling 2 Mini | 1/10 | 29,614 | 95a726b | Replies of up to 16,384 tokens |
| NutAssemblyRound | no_calculation | Inkling 2 Mini | 5/100 | 24,407 | bf38f40 | 0/10 on seeds 0 to 9 |
| NutAssemblyRound | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| NutAssemblySquare | robosuite | Inkling 2 Mini | 5/100 | 21,784 | 55d799b | 0/10 on seeds 0 to 9 |
| NutAssemblySquare | robosuite | Inkling 2 Mini | 4/100 | 20,460 | 194ee73 | Prompt says where the camera height is measured from; 0/10 on seeds 0 to 9 |
| NutAssemblySquare | named_part | Inkling 2 Mini | 6/100 | 20,382 | befb178 | 0/10 on seeds 0 to 9 |
| NutAssemblySquare | robosuite | Inkling 2 Mini | 1/10 | 28,641 | 95a726b | Replies of up to 16,384 tokens |
| NutAssemblySquare | no_calculation | Inkling 2 Mini | 4/100 | 24,649 | 832c49f | 1/10 on seeds 0 to 9 |
| NutAssemblySquare | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| PickPlaceMilk | robosuite | Inkling 2 Mini | 5/100 | 21,909 | 55d799b | 2/10 on seeds 0 to 9 |
| PickPlaceMilk | robosuite | Inkling 2 Mini | 1/10 | 30,268 | 95a726b | Replies of up to 16,384 tokens |
| PickPlaceMilk | camera_zero | Inkling 2 Mini | 6/100 | 22,190 | ae6ddf7 | 1/10 on seeds 0 to 9; this text is now the robosuite prompt |
| PickPlaceMilk | no_calculation | Inkling 2 Mini | 4/100 | 25,662 | bf38f40 | 1/10 on seeds 0 to 9 |
| PickPlaceMilk | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| PickPlaceBread | robosuite | Inkling 2 Mini | 28/100 | 19,114 | 55d799b | 4/10 on seeds 0 to 9 |
| PickPlaceBread | robosuite | Inkling 2 Mini | 2/10 | 24,284 | 95a726b | Replies of up to 16,384 tokens |
| PickPlaceBread | camera_zero | Inkling 2 Mini | 42/100 | 19,321 | ae6ddf7 | 4/10 on seeds 0 to 9; this text is now the robosuite prompt |
| PickPlaceBread | no_calculation | Inkling 2 Mini | 20/100 | 23,824 | bf38f40 | 1/10 on seeds 0 to 9 |
| PickPlaceBread | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| PickPlaceCereal | robosuite | Inkling 2 Mini | 1/100 | 21,607 | 55d799b | 0/10 on seeds 0 to 9 |
| PickPlaceCereal | robosuite | Inkling 2 Mini | 0/10 | 38,079 | 95a726b | Replies of up to 16,384 tokens |
| PickPlaceCereal | camera_zero | Inkling 2 Mini | 3/100 | 21,172 | ae6ddf7 | 0/10 on seeds 0 to 9; this text is now the robosuite prompt |
| PickPlaceCereal | no_calculation | Inkling 2 Mini | 0/100 | 27,003 | bf38f40 | 0/10 on seeds 0 to 9 |
| PickPlaceCereal | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| PickPlaceCan | robosuite | Inkling 2 Mini | 16/100 | 20,471 | 55d799b | 3/10 on seeds 0 to 9 |
| PickPlaceCan | robosuite | Inkling 2 Mini | 3/10 | 28,581 | 95a726b | Replies of up to 16,384 tokens |
| PickPlaceCan | camera_zero | Inkling 2 Mini | 27/100 | 23,315 | ae6ddf7 | 1/10 on seeds 0 to 9; this text is now the robosuite prompt |
| PickPlaceCan | no_calculation | Inkling 2 Mini | 10/100 | 23,488 | bf38f40 | 0/10 on seeds 0 to 9 |
| PickPlaceCan | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| Door | robosuite | Inkling 2 Mini | 1/100 | 22,986 | 55d799b | 0/10 on seeds 0 to 9 |
| Door | robosuite | Inkling 2 Mini | 2/100 | 20,946 | 194ee73 | Prompt says where the camera height is measured from; 0/10 on seeds 0 to 9 |
| Door | named_part | Inkling 2 Mini | 0/100 | 19,173 | befb178 | 0/10 on seeds 0 to 9 |
| Door | robosuite | Inkling 2 Mini | 0/10 | 25,885 | 95a726b | Replies of up to 16,384 tokens |
| Door | no_calculation | Inkling 2 Mini | 1/100 | 18,188 | bf38f40 | 0/10 on seeds 0 to 9 |
| Door | robosuite | Claude Opus 5.6 | 9/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
| Wipe | robosuite | Inkling 2 Mini | 27/100 | 15,216 | 55d799b | 5/10 on seeds 0 to 9 |
| Wipe | robosuite | Inkling 2 Mini | 40/100 | 17,422 | 194ee73 | Prompt says where the camera height is measured from; 3/10 on seeds 0 to 9 |
| Wipe | robosuite | Inkling 2 Mini | 3/10 | 16,730 | 95a726b | Replies of up to 16,384 tokens |
| Wipe | no_calculation | Inkling 2 Mini | 8/100 | 13,364 | bf38f40 | 0/10 on seeds 0 to 9 |
| Wipe | robosuite | Claude Opus 5.6 | 10/10 | not measured | b0f614c | Subagents through play.py, at most 38 turns |
