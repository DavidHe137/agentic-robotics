"""Score one finished build with BrickLayer's checks and render it. Usage: score.py NAME ARM OUT"""
import json, os, sys, traceback, warnings
from pathlib import Path

from bricklayer.io.reader import from_ldraw
from bricklayer.io.writer import to_ldraw
from brickwright import TestContext
from brickwright.config import Config
from brickwright.tools.build_execution import create_build
from brickwright import _build_template

name, arm, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])


def main():
    row = {"name": name, "arm": arm, "valid": False}
    (out / "final").mkdir(exist_ok=True)
    skipped = 0
    build = None
    try:
        if arm == "bw":
            root = max((p for p in (out / "records" / name).iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime)
            meta = json.loads((root / "meta.json").read_text())
            row.update({k: meta.get(k) for k in ("status", "stop_reason", "turns", "validations", "usage", "timing", "tool_calls", "validation_failures", "finalized")})
            row["resets"] = json.loads((out / "records" / name / "resets.json").read_text())
            for source in [root / "build.py", *sorted((root / "snapshots").glob("*/build.py"), reverse=True)]:
                try:
                    build = create_build(source)
                    row["source"] = str(source.relative_to(root))
                    break
                except Exception as exc:
                    row.setdefault("build_error", repr(exc)[:300])
        else:
            work = out / "alone" / name
            if (work / "run.json").exists():
                row.update(json.loads((work / "run.json").read_text()))
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                build = from_ldraw((work / "model.ldr").read_text(errors="replace"))
            row["import_warnings"] = [str(w.message)[:300] for w in caught]
        tests = TestContext(build)
        checks = [tests.check_no_floating(), tests.check_no_collisions(), tests.check_connected(expected_components=1)]
        row.update({c.name: c.passed for c in checks})
        row["details"] = {c.name: (c.detail or "")[:1500] for c in checks if not c.passed}
        row["parts"] = build.brick_count
        row["unique"] = len({str(getattr(e, "part_id", e)) for e in build.list_elements()})
        row["untouched"] = arm == "bw" and (root / "build.py").read_text() == Path(_build_template.__file__).read_text()
        row["valid"] = build.brick_count > 0 and not row["untouched"] and checks[0].passed and checks[1].passed and not row.get("import_warnings")
        (out / "final" / f"{arm}-{name}.ldr").write_text(to_ldraw(build))
    except Exception:
        row["error"] = traceback.format_exc()[-1500:]
    with open(out / "results.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row)[:1500])


if __name__ == "__main__":
    main()
