"""X-Harness on LIBERO without a VLA: the paper's code, with the "policy" control removed because there is no VLA server."""
import sys

from x_harness.benchmarks.libero import contract
from x_harness.cli import main

for controls in (contract.CONTROLS, contract.CONTRACT.controls):
    controls["panda"] = tuple(c for c in controls["panda"] if c != "policy")
sys.exit(main(sys.argv[1:]))
