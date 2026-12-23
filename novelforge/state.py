"""工作区与状态机。

每个作品一个纯文件工作区（默认 ~/.novelforge/workspaces/<slug>/）：

    bible.yaml      Bible Pack，唯一大纲事实源
    state.json      阶段、进度、事件历史（可 diff）
    drafts/         章节正文（M1 由写作引擎写入）
    runs/           每次运行的日志与审计（M1 起）

状态机刻意做得很小：draft -> locked -> writing -> done。
它是后续编排器的地基，保证断电重跑时不会重复计费或跳步。
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import bible as bible_mod

STATE_SCHEMA = 1
STAGES = ("draft", "locked", "writing", "done")

_ALLOWED: dict[str, set[str]] = {
    "draft": {"locked"},
    "locked": {"draft", "writing"},
    "writing": {"writing", "done"},
    "done": {"writing"},
}


class WorkspaceError(Exception):
    """工作区或状态转换错误。"""


def home() -> Path:
    """返回工作区根目录；可用 NOVELFORGE_HOME 覆盖（测试/多用户用）。"""
    return Path(os.environ.get("NOVELFORGE_HOME") or (Path.home() / ".novelforge")).expanduser()


def slugify(name: str) -> str:
    s = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", name.strip()).strip("-")
    return s or "untitled"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Workspace:
    root: Path

    # ---- 路径 ----
    @property
    def state_path(self) -> Path:
        return self.root / "state.json"

    @property
    def bible_path(self) -> Path:
        return self.root / "bible.yaml"

    @property
    def drafts_dir(self) -> Path:
        return self.root / "drafts"

    # ---- 生命周期 ----
    @classmethod
    def create(cls, root: Path, name: str, bible: dict[str, Any]) -> "Workspace":
        if root.exists():
            raise WorkspaceError(f"工作区已存在: {root}")
        root.mkdir(parents=True)
        ws = cls(root)
        ws.drafts_dir.mkdir()
        (root / "runs").mkdir()
        bible_mod.dump(bible, ws.bible_path)
        _, _, total = bible_mod.counts(bible)
        ws.state = {
            "schema": STATE_SCHEMA,
            "slug": root.name,
            "name": name,
            "stage": "draft",
            "chapters_total": total,
            "chapters_done": 0,
            "created_at": _now(),
            "updated_at": _now(),
            "history": [
                {"at": _now(), "event": "created", "detail": f"{total} chapters in bible"}
            ],
        }
        ws.save()
        return ws

    @classmethod
    def load(cls, root: Path) -> "Workspace":
        ws = cls(root)
        if not ws.state_path.exists():
            raise WorkspaceError(f"不是有效的工作区（缺少 state.json）: {root}")
        ws.state = json.loads(ws.state_path.read_text(encoding="utf-8"))
        return ws

    def save(self) -> None:
        self.state["updated_at"] = _now()
        self.state_path.write_text(
            json.dumps(self.state, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    # ---- 状态转换 ----
    def transition(self, to: str, event: str, detail: str = "") -> None:
        current = self.state["stage"]
        if to not in STAGES:
            raise WorkspaceError(f"未知阶段: {to}")
        if to != current and to not in _ALLOWED.get(current, set()):
            raise WorkspaceError(f"不允许的状态转换: {current} -> {to}")
        self.state["stage"] = to
        self.state["history"].append({"at": _now(), "event": event, "detail": detail})
        self.save()

    def lock(self) -> None:
        """锁定大纲：先校验 Bible，失败则拒绝。"""
        data = bible_mod.load(self.bible_path)
        result = bible_mod.validate(data)
        if not result.ok:
            raise WorkspaceError(
                "Bible 校验未通过，不能锁定：\n" + "\n".join(f"  - {e}" for e in result.errors)
            )
        self.transition("locked", "locked", "bible validated")

    def write_chapter(self, index: int, title: str, text: str) -> Path:
        """写入一章正文并推进计数（M0 由 demo 使用，M1 由写作引擎适配器回写）。"""
        if self.state["stage"] not in ("writing", "done"):
            raise WorkspaceError(f"当前阶段 {self.state['stage']} 不能写章节，请先 lock 并开始写作")
        self.drafts_dir.mkdir(exist_ok=True)
        safe_title = re.sub(r'[\\/:*?"<>|\s]+', "_", title).strip("_") or "chapter"
        path = self.drafts_dir / f"{index:03d}-{safe_title}.md"
        path.write_text(text, encoding="utf-8")
        done = len(list(self.drafts_dir.glob("*.md")))
        self.state["chapters_done"] = done
        self.state["history"].append(
            {"at": _now(), "event": "chapter_written", "detail": f"#{index} {title}"}
        )
        self.save()
        return path


def list_workspaces(base: Path | None = None) -> list[Workspace]:
    base = base or (home() / "workspaces")
    if not base.exists():
        return []
    out: list[Workspace] = []
    for child in sorted(base.iterdir()):
        if child.is_dir() and (child / "state.json").exists():
            try:
                out.append(Workspace.load(child))
            except Exception:  # 损坏的工作区跳过，不拖垮列表
                continue
    return out


def resolve(slug: str | None) -> Workspace:
    """按 slug（或名字）定位工作区；slug 为空且只有一个工作区时自动选中。"""
    base = home() / "workspaces"
    if slug:
        cand = base / slug
        if cand.exists():
            return Workspace.load(cand)
        for ws in list_workspaces(base):
            if ws.state.get("name") == slug or ws.state.get("slug") == slug:
                return ws
        raise WorkspaceError(f"找不到工作区: {slug}")
    items = list_workspaces(base)
    if len(items) == 1:
        return items[0]
    if not items:
        raise WorkspaceError("还没有工作区，先运行 `novelforge init <书名>`")
    raise WorkspaceError("有多个工作区，请指定名称: " + ", ".join(w.root.name for w in items))
