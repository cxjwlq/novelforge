"""Bible Pack v1：novelforge 的核心资产。

一份 Bible 定义整本书的「不可协商事实」：世界观、角色、舞台路线图、
情节单元、逐章章纲与写作规则。它既是 harnessNovel 拆书结果的规范化出口，
也是 ainovel-cli 写作引擎的唯一大纲来源。

本模块只做读取、写回与校验，不依赖任何大模型。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

SCHEMA_VERSION = 1
ROLES = {"protagonist", "antagonist", "supporting"}


class BibleError(Exception):
    """Bible 读写失败（文件缺失、YAML 语法错误等）。"""


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _non_empty(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != ""


def load(path: str | Path) -> dict[str, Any]:
    """读取 Bible 文件，返回原始 dict（不做字段校验）。"""
    p = Path(path)
    if not p.exists():
        raise BibleError(f"Bible 文件不存在: {p}")
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise BibleError(f"YAML 解析失败: {exc}") from exc
    if not isinstance(data, dict):
        raise BibleError("Bible 顶层必须是 mapping（键值对象）")
    return data


def dump(data: dict[str, Any], path: str | Path) -> Path:
    """把 Bible 写回文件，保持字段顺序与中文可读。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    return p


def counts(data: dict[str, Any]) -> tuple[int, int, int]:
    """返回 (舞台数, 情节单元数, 章节数)。用于进度展示。"""
    stages = data.get("stages") or []
    arcs = 0
    chapters = 0
    for stage in stages:
        for arc in (stage or {}).get("arcs") or []:
            arcs += 1
            chapters += len((arc or {}).get("chapters") or [])
    return len(stages), arcs, chapters


def chapter_index(data: dict[str, Any]) -> list[dict[str, Any]]:
    """按出现顺序展平成章节列表，附带所属舞台/情节单元。"""
    out: list[dict[str, Any]] = []
    for stage in data.get("stages") or []:
        for arc in (stage or {}).get("arcs") or []:
            for ch in (arc or {}).get("chapters") or []:
                out.append(
                    {
                        "index": ch.get("index"),
                        "title": ch.get("title", ""),
                        "outline": ch.get("outline", ""),
                        "stage_id": (stage or {}).get("id"),
                        "arc_id": (arc or {}).get("id"),
                    }
                )
    out.sort(key=lambda c: c.get("index") or 0)
    return out


def validate(data: dict[str, Any]) -> ValidationResult:
    """校验 Bible v1。返回结构化错误列表，绝不因缺字段抛异常。"""
    res = ValidationResult()
    if not isinstance(data, dict):
        res.errors.append("顶层必须是 mapping")
        return res

    if data.get("schema_version") != SCHEMA_VERSION:
        res.errors.append(
            f"schema_version 必须为 {SCHEMA_VERSION}，当前为 {data.get('schema_version')!r}"
        )

    meta = data.get("meta")
    if not isinstance(meta, dict):
        res.errors.append("缺少 meta 段")
    else:
        if not _non_empty(meta.get("title")):
            res.errors.append("meta.title 不能为空")
        if not _non_empty(meta.get("premise")):
            res.errors.append("meta.premise 不能为空（一句话故事前提）")
        total = meta.get("target_chapters")
        if total is not None and (
            not isinstance(total, int) or isinstance(total, bool) or total <= 0
        ):
            res.errors.append("meta.target_chapters 必须是正整数")

    world = data.get("world")
    if not isinstance(world, dict) or not _non_empty(world.get("summary")):
        res.errors.append("world.summary 不能为空")

    characters = data.get("characters")
    if not isinstance(characters, list) or not characters:
        res.errors.append("characters 至少需要 1 个角色")
    else:
        seen_ids: set[str] = set()
        for i, c in enumerate(characters):
            p = f"characters[{i}]"
            if not isinstance(c, dict):
                res.errors.append(f"{p} 必须是 mapping")
                continue
            cid = c.get("id")
            if not _non_empty(cid):
                res.errors.append(f"{p}.id 不能为空")
            elif cid in seen_ids:
                res.errors.append(f"{p}.id 重复: {cid}")
            else:
                seen_ids.add(cid)
            if not _non_empty(c.get("name")):
                res.errors.append(f"{p}.name 不能为空")
            role = c.get("role", "supporting")
            if role not in ROLES:
                res.errors.append(f"{p}.role 必须是 {sorted(ROLES)} 之一，当前为 {role!r}")

    stages = data.get("stages")
    if not isinstance(stages, list) or not stages:
        res.errors.append("stages 至少需要 1 个舞台")
        stages = []

    stage_ids: set[str] = set()
    numbers: list[int] = []
    for si, stage in enumerate(stages):
        sp = f"stages[{si}]"
        if not isinstance(stage, dict):
            res.errors.append(f"{sp} 必须是 mapping")
            continue
        sid = stage.get("id")
        if not _non_empty(sid):
            res.errors.append(f"{sp}.id 不能为空")
        elif sid in stage_ids:
            res.errors.append(f"{sp}.id 重复: {sid}")
        else:
            stage_ids.add(sid)
        if not _non_empty(stage.get("title")):
            res.errors.append(f"{sp}.title 不能为空")

        arcs = stage.get("arcs")
        if not isinstance(arcs, list) or not arcs:
            res.errors.append(f"{sp}.arcs 至少需要 1 个情节单元")
            continue
        arc_ids: set[str] = set()
        for ai, arc in enumerate(arcs):
            ap = f"{sp}.arcs[{ai}]"
            if not isinstance(arc, dict):
                res.errors.append(f"{ap} 必须是 mapping")
                continue
            aid = arc.get("id")
            if not _non_empty(aid):
                res.errors.append(f"{ap}.id 不能为空")
            elif aid in arc_ids:
                res.errors.append(f"{ap}.id 重复: {aid}")
            else:
                arc_ids.add(aid)
            if not _non_empty(arc.get("summary")):
                res.errors.append(f"{ap}.summary 不能为空")

            chapters = arc.get("chapters")
            if not isinstance(chapters, list) or not chapters:
                res.errors.append(f"{ap}.chapters 至少需要 1 章")
                continue
            for ci, ch in enumerate(chapters):
                cp = f"{ap}.chapters[{ci}]"
                if not isinstance(ch, dict):
                    res.errors.append(f"{cp} 必须是 mapping")
                    continue
                idx = ch.get("index")
                if not isinstance(idx, int) or isinstance(idx, bool) or idx <= 0:
                    res.errors.append(f"{cp}.index 必须是正整数")
                else:
                    numbers.append(idx)
                if not _non_empty(ch.get("outline")):
                    res.errors.append(f"{cp}.outline 不能为空")

    if numbers:
        dup = sorted({n for n in numbers if numbers.count(n) > 1})
        if dup:
            res.errors.append(f"章序号重复: {dup}")
        elif sorted(numbers) != list(range(1, len(numbers) + 1)):
            preview = sorted(numbers)[:6]
            res.errors.append(f"章序号必须从 1 起连续递增，当前前几项: {preview}")

    rules = data.get("rules")
    if rules is not None:
        if not isinstance(rules, list):
            res.errors.append("rules 必须是列表")
        else:
            rule_ids: set[str] = set()
            for i, rule in enumerate(rules):
                rp = f"rules[{i}]"
                if not isinstance(rule, dict):
                    res.errors.append(f"{rp} 必须是 mapping")
                    continue
                rid = rule.get("id")
                if not _non_empty(rid):
                    res.errors.append(f"{rp}.id 不能为空")
                elif rid in rule_ids:
                    res.errors.append(f"{rp}.id 重复: {rid}")
                else:
                    rule_ids.add(rid)
                if not _non_empty(rule.get("text")):
                    res.errors.append(f"{rp}.text 不能为空")

    if res.ok:
        total = (data.get("meta") or {}).get("target_chapters")
        _, _, chapter_total = counts(data)
        if isinstance(total, int) and total != chapter_total:
            res.warnings.append(
                f"meta.target_chapters={total} 与已规划章节数 {chapter_total} 不一致"
            )
    return res
