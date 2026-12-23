"""ainovel-cli 适配器（长篇写作引擎，Apache-2.0 上游）。"""

from __future__ import annotations

import shutil
import subprocess

from .base import Adapter, AdapterStatus


class AiNovelAdapter(Adapter):
    name = "ainovel-cli"
    binary = "ainovel-cli"

    def probe(self) -> AdapterStatus:
        path = shutil.which(self.binary)
        if not path:
            return AdapterStatus(
                self.name,
                False,
                detail="未找到 `ainovel-cli`（见 https://github.com/voocel/ainovel-cli）",
            )
        version = None
        try:
            proc = subprocess.run(
                [path, "--version"], capture_output=True, text=True, timeout=8
            )
            version = (proc.stdout or proc.stderr or "").strip().splitlines()[0][:80] or None
        except Exception as exc:  # 探测失败不应影响 doctor 其余输出
            return AdapterStatus(self.name, True, detail=f"{path}（版本探测失败: {exc}）")
        return AdapterStatus(self.name, True, version=version, detail=f"{path}（M1 以 --headless 子进程调用）")
