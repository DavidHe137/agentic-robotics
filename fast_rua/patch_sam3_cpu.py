import sys
from pathlib import Path

server, sam3, out = map(Path, sys.argv[1:])


def edit(path, pairs, to=None):
    s = path.read_text()
    for a, b in pairs:
        assert a in s, (path, a)
        s = s.replace(a, b)
    (to or path).write_text(s)


edit(sam3 / "model/position_encoding.py", [('device="cuda")', 'device="cpu")')])
edit(sam3 / "model/decoder.py", [('device="cuda"', 'device="cpu"'), ('device_type="cuda"', 'device_type="cpu"')])
edit(sam3 / "model/geometry_encoders.py", [("scale.pin_memory().to(device=boxes_xyxy.device, non_blocking=True)", "scale.to(device=boxes_xyxy.device)")])
edit(sam3 / "perflib/fused.py", [("torch.bfloat16", "torch.float32")])
s = server.read_text()
memory, trim = s.index("        c = torch.cuda\n        return {"), s.index("        c = torch.cuda\n        if c.memory")
s = (s[:memory] + '        return {"torch_alloc_mb": 0, "torch_reserved_mb": 0, "torch_peak_mb": 0}' + s[s.index("\n\n", memory):trim]
     + "        return" + s[s.index("\n\n", trim):])
out.write_text(s)
edit(out, [('        if not torch.cuda.is_available():\n            raise RuntimeError("no CUDA device is visible")\n', ""),
           ('model.to("cuda")', 'model.to("cpu")'), ('device="cuda"', 'device="cpu"'), ("torch.cuda.get_device_name(0)", '"cpu"'),
           ('torch.autocast("cuda", dtype=torch.bfloat16, cache_enabled=False)', 'torch.autocast("cpu", enabled=False)'), ("t.to(torch.bfloat16)", "t"), ('t.to("cuda", non_blocking=True)', 't.to("cpu")'),
           ("dtype=t.dtype, pin_memory=True)", "dtype=t.dtype)"), ("    torch.cuda.reset_peak_memory_stats()\n", "")])
