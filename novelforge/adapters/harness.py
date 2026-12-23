"""harnessNovel 适配器（拆书 / 结构规划，GPL-3.0 上游）。"""

from __future__ import annotations

import importlib.metadata
import shutil

from .base import Adapter, AdapterStatus


class HarnessNovelAdapter(Adapter):
    name = "harnessNovel"
    binary = "novel"

    def probe(self) -> AdapterStatus:
        path = shutil.which(self.binary)
        if not path:
            return AdapterStatus(
                self.name, False, detail="未找到 `novel` 命令（pip install harnessNovel）"
            )
        version = None
        try:
            version = importlib.metadata.version("harnessNovel")
        except importlib.metadata.PackageNotFoundError:
            version = "unknown"
        return AdapterStatus(
            self.name,
            True,
            version=version,
            detail=f"{path}（M1 将调用其 Web API 的 54 个接口 / 工作区文件）",
        )
