"""novelforge 命令行入口。"""

from __future__ import annotations

import argparse
import copy
import json
import os
import platform
import sys
from pathlib import Path

from . import __version__, bible as bible_mod
from . import demo as demo_mod
from . import state as state_mod
from .adapters import ALL_ADAPTERS


def _print_validation(result: bible_mod.ValidationResult, label: str) -> None:
    if result.ok:
        print(f"✓ {label} 校验通过" + (f"（{len(result.warnings)} 条提醒）" if result.warnings else ""))
    else:
        print(f"✗ {label} 校验失败，共 {len(result.errors)} 处:")
        for err in result.errors:
            print(f"  - {err}")
    for warn in result.warnings:
        print(f"  ! {warn}")


def cmd_init(args: argparse.Namespace) -> int:
    if args.bible:
        data = bible_mod.load(args.bible)
    else:
        data = copy.deepcopy(demo_mod.demo_bible())
        data.setdefault("meta", {})["title"] = args.name
    root = state_mod.home() / "workspaces" / state_mod.slugify(args.name)
    ws = state_mod.Workspace.create(root, args.name, data)
    print(f"✓ 已创建工作区: {root}")
    print(f"  阶段: draft  |  章节: {ws.state['chapters_total']}  |  文件: {ws.bible_path}")
    result = bible_mod.validate(data)
    if not result.ok:
        _print_validation(result, "Bible")
        print("  修改 bible.yaml 后重试: novelforge lock")
    else:
        print("  下一步: novelforge lock  （校验并锁定大纲）")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    data = bible_mod.load(args.path)
    result = bible_mod.validate(data)
    _print_validation(result, args.path)
    if result.ok:
        stages, arcs, chapters = bible_mod.counts(data)
        print(f"  规模: {stages} 舞台 / {arcs} 情节单元 / {chapters} 章")
    return 0 if result.ok else 2


def cmd_lock(args: argparse.Namespace) -> int:
    ws = state_mod.resolve(args.slug)
    ws.lock()
    print(f"✓ 大纲已锁定: {ws.state['name']}  ->  locked（仍可修改 Bible，但需先解锁）")
    print("  下一步: 开始写作（M1 接入 ainovel-cli headless）")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    ws = state_mod.resolve(args.slug)
    if args.json:
        out = dict(ws.state)
        out["workspace"] = str(ws.root)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    s = ws.state
    total = s.get("chapters_total", 0)
    done = s.get("chapters_done", 0)
    print(f"书名    {s.get('name')}")
    print(f"工作区  {ws.root}")
    print(f"阶段    {s.get('stage')}")
    print(f"进度    {done} / {total} 章")
    print(f"更新    {s.get('updated_at')}")
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    demo_mod.run_demo()
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    print(f"novelforge {__version__}")
    print(f"python     {platform.python_version()}  ({sys.executable})")
    print(f"workspace  {state_mod.home()}")
    missing = 0
    for adapter in ALL_ADAPTERS:
        st = adapter.probe()
        mark = "✓" if st.available else "✗"
        if not st.available:
            missing += 1
        version = f" {st.version}" if st.version else ""
        print(f"{mark} {st.name:<14}{version}  {st.detail}")
    if missing:
        print("\n上游引擎未全部就绪：M0（init/validate/lock/status/demo）不受影响，M1 需要它们。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="novelforge",
        description="novelforge：把拆书规划与长篇写作引擎接进同一个控制台的开源小说工作台。",
    )
    parser.add_argument("--version", action="version", version=f"novelforge {__version__}")
    parser.add_argument("--home", default=None, help="工作区根目录（默认 ~/.novelforge）")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="用 Bible 创建工作区")
    p.add_argument("name", help="书名")
    p.add_argument("--bible", default=None, help="Bible YAML 路径（缺省用内置模板）")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("validate", help="校验一份 Bible")
    p.add_argument("path")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("lock", help="校验并锁定大纲（draft -> locked）")
    p.add_argument("slug", nargs="?", default=None)
    p.set_defaults(func=cmd_lock)

    p = sub.add_parser("status", help="查看工作区进度")
    p.add_argument("slug", nargs="?", default=None)
    p.add_argument("--json", action="store_true", help="输出 JSON（供脚本/薄壳读取）")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("demo", help="离线模拟一次完整流程（无需 Key）")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("doctor", help="探测运行环境与两个上游引擎")
    p.set_defaults(func=cmd_doctor)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.home:
        os.environ["NOVELFORGE_HOME"] = args.home
    try:
        return args.func(args)
    except (bible_mod.BibleError, state_mod.WorkspaceError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
