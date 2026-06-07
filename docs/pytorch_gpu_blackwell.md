---
name: pytorch-gpu-blackwell-uv-setup
description: PyTorch GPU-Setup für NVIDIA RTX 5000 Series (Blackwell, sm_120) mit uv — CUDA 12.8 Index erforderlich
metadata:
  type: feedback
---

RTX 5000 Series (Blackwell, sm_120) braucht CUDA 12.8+ → PyTorch-Wheels von PyPI reichen nicht.

**Why:** Standard `pip install torch` / PyPI-Wheels kennen `sm_120` nicht und fallen auf CPU zurück.
Lösung ist der explizite cu128-Index in uv.

**How to apply:** Bei jedem neuen Python-Projekt mit PyTorch-GPU auf RTX 5000er-Karte:

```toml
[[tool.uv.index]]
name = "pytorch-cu128"
url  = "https://download.pytorch.org/whl/cu128"
explicit = true

[tool.uv.sources]
torch = { index = "pytorch-cu128" }
# Optional: torchvision, torchaudio ebenfalls
```

Getestete Auflösung: `torch==2.11.0+cu128`, Python 3.13, Windows, RTX 5070 Ti.
Host-Treiber: Studio/Game-Ready ≥ 572.x; CUDA Toolkit 12.8.
