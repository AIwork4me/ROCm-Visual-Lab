"""EP03. Compare views on the same GPU. No allocator measurement."""

import torch

assert torch.version.hip and torch.cuda.is_available()
print(torch.__version__, torch.version.hip, torch.cuda.get_device_name(0))
x = torch.tensor([[1, 2, 3]], dtype=torch.float32, device="cuda")
a = x.expand(1000, 3)
b = x.repeat(1000, 1)
for t in (x, a, b):
    print(
        t.device,
        t.shape,
        t.stride(),
        t.nbytes,
        t.untyped_storage().nbytes(),
        t.data_ptr() == x.data_ptr(),
    )
assert a.nbytes == b.nbytes == 12000
assert a.untyped_storage().nbytes() == 12 and a.stride(0) == 0
assert b.untyped_storage().nbytes() == 12000
assert a.data_ptr() == x.data_ptr() != b.data_ptr()
