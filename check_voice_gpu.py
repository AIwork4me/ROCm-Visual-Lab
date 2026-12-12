"""Run on Windows gfx1151 with the pinned ROCm stack and local VoiceDesign."""

import tempfile
from pathlib import Path

import torch
from torch.utils._python_dispatch import TorchDispatchMode

import app
from studio import MODELS
from voice import gpu_model


class RejectBrokenCast(TorchDispatchMode):
    def __torch_dispatch__(self, func, types, args=(), kwargs=None):
        kwargs = kwargs or {}
        if (
            func == torch.ops.aten._to_copy.default
            and args[0].dtype == torch.long
            and kwargs.get("dtype") == torch.float32
        ):
            raise AssertionError("RoPE still launches int64 -> float32 copy")
        return func(*args, **kwargs)


def check_rope(folder):
    model = gpu_model(MODELS["VoiceDesign"], folder / "host.json")
    talker = model.model.talker
    for pads in ([0], [0, 7, 42, 93]):
        mask = torch.tensor([[0] * n + [1] * (143 - n) for n in pads])
        # Reference math only. The loaded model and the tested path stay on GPU.
        expected = type(talker).get_rope_index(talker, mask)
        with RejectBrokenCast():
            actual = talker.get_rope_index(mask.cuda())
        for result, reference in zip(actual, expected, strict=True):
            assert result.is_cuda
            torch.testing.assert_close(result.cpu(), reference, rtol=0, atol=0)
    print("PASS M40 and padded batch RoPE positions and deltas")


def check_failure(folder):
    app.job.update(action="audition", step=2)
    try:
        app.run(
            folder,
            "print('CUDA error: unspecified launch failure'); "
            "print('cleanup\\n' * 15); raise SystemExit(1)",
        )
    except RuntimeError as exc:
        assert "ROCm" in str(exc) and app.job.get("gpu_error"), str(exc)
    else:
        raise AssertionError("GPU failure reported as success")
    print("PASS GPU failure survives native cleanup output")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check_rope(Path(tmp))
        check_failure(Path(tmp))
