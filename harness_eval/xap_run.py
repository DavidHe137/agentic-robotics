"""X-Harness on LIBERO without a VLA: the paper's code, with the "policy" control removed because there is no VLA server.

Test seeds 0 and 1 start from LIBERO init states 0 and 1, the held-out episodes of our own harness sweep (upstream: 10 and 11).
"""
import sys

from x_harness.benchmarks.libero import contract, tasks
from x_harness.cli import main
from x_harness.harness import vlm

for controls in (contract.CONTROLS, contract.CONTRACT.controls):
    controls["panda"] = tuple(c for c in controls["panda"] if c != "policy")
for seeds in tasks.SEED_MAP.values():
    seeds.update({0: 0, 1: 1})
# Inkling needs more than the default 300 s to write a whole program.
vlm.VLMClient.__init__.__kwdefaults__["timeout"] = 1200.0
sys.exit(main(sys.argv[1:]))
