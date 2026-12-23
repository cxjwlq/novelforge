"""adapter 基类：novelforge 与上游引擎之间的唯一边界。

约定：
- 只通过「子进程 + 文件 / HTTP」与上游交互，不 import 其源码（许可证隔离）。
- M0 只实现 probe()（探测是否安装），具体动作抛 NotImplementedError，
  在 M1 补齐。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AdapterStatus:
    name: str
    available: bool
    version: str | None = None
    detail: str = ""


class Adapter:
    name = "base"

    def probe(self) -> AdapterStatus:
        raise NotImplementedError

    def decompose(self, *args, **kwargs):
        """读参考小说 -> 生成 Bible（M1 实现）。"""
        raise NotImplementedError(f"{self.name}: decompose 属于 M1，M0 仅有接口")

    def write_chapters(self, *args, **kwargs):
        """按 Bible 写章节并回写工作区（M1 实现）。"""
        raise NotImplementedError(f"{self.name}: write_chapters 属于 M1，M0 仅有接口")
