"""Run manually on ROCm. Model input data size, not allocator use."""

import torch

assert torch.version.hip and torch.cuda.is_available()
print(torch.__version__, torch.version.hip, torch.cuda.get_device_name(0))
x = torch.ones(1_000_000, device="cuda:0", dtype=torch.float32)
for t in (x, x.half()):
    print(t.device, t.dtype, t.numel(), t.element_size(), t.nbytes)
    assert t.nbytes == t.numel() * t.element_size()
a = torch.tensor([2048.0, 2049.0, 2050.0, 2051.0, 2052.0], device=x.device)
b = a.half().float()
print(a, b)
assert b.tolist() == [2048, 2048, 2050, 2052, 2052]
