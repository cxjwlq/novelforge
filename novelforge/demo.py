"""novelforge demo：不联网、不花一分钱，把状态机与工作区跑一遍。

它只做一件事：用示例 Bible 走完 draft -> locked -> writing -> done，
过程中写入 5 个占位章节文件。用来验证安装、理解产物布局与状态流转。
"""

from __future__ import annotations

import shutil
from pathlib import Path

from . import bible as bible_mod
from .state import Workspace, home

TEMPLATE = Path(__file__).parent / "templates" / "bible.yaml"


def demo_bible() -> dict:
    """优先读取包内模板；读不到时用内置最小 Bible 兜底。"""
    if TEMPLATE.exists():
        return bible_mod.load(TEMPLATE)
    return {
        "schema_version": 1,
        "meta": {"title": "示例书", "premise": "一个最小可用的示例故事前提", "target_chapters": 1},
        "world": {"summary": "示例世界"},
        "characters": [{"id": "hero", "name": "主角", "role": "protagonist"}],
        "stages": [
            {
                "id": "stage_01",
                "title": "第一舞台",
                "goal": "目标",
                "arcs": [
                    {
                        "id": "arc_01",
                        "summary": "开篇",
                        "chapters": [{"index": 1, "title": "第一章", "outline": "开端。"}],
                    }
                ],
            }
        ],
    }


def run_demo(base: Path | None = None) -> Workspace:
    root = (base or home()) / "workspaces" / "demo"
    if root.exists():
        shutil.rmtree(root)

    data = demo_bible()
    ws = Workspace.create(root, "示例 · " + data["meta"]["title"], data)
    print(f"[1/5] 创建工作区 {root}  (阶段: draft, 共 {ws.state['chapters_total']} 章)")

    ws.lock()
    print("[2/5] 校验 Bible 并锁定大纲  -> locked")

    ws.transition("writing", "writing_started", "demo simulated engine")
    print("[3/5] 进入写作  -> writing")

    chapters = bible_mod.chapter_index(data)
    for ch in chapters:
        stub = (
            f"# 第 {ch['index']} 章 {ch['title']}\n\n"
            f"> 大纲: {ch['outline']}\n\n"
            "（demo 占位正文：M1 起由 ainovel-cli headless 写入真实内容）\n"
        )
        ws.write_chapter(ch["index"], ch["title"], stub)
        score = 82 + (ch["index"] * 7) % 15
        print(f"      第 {ch['index']:>3} 章 {ch['title']}  ✓  评审 {score}")

    ws.transition("done", "finished", f"{len(chapters)} chapters")
    print(f"[4/5] 全部章节写入  -> done ({ws.state['chapters_done']}/{ws.state['chapters_total']})")
    print(f"[5/5] 产物: {ws.drafts_dir}  |  状态: {ws.state_path}")
    print("\n下一步: novelforge status         查看进度")
    print("         novelforge doctor         探测上游引擎是否可用")
    return ws
