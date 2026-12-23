import copy
from pathlib import Path

import pytest

from novelforge import bible

TEMPLATE = Path(__file__).resolve().parents[1] / "novelforge" / "templates" / "bible.yaml"


def sample() -> dict:
    return bible.load(TEMPLATE)


def test_template_is_valid():
    data = sample()
    res = bible.validate(data)
    assert res.ok, res.errors
    assert bible.counts(data) == (1, 2, 5)


def test_examples_copy_stays_in_sync():
    example = Path(__file__).resolve().parents[1] / "examples" / "bible.yaml"
    assert example.read_text(encoding="utf-8") == TEMPLATE.read_text(encoding="utf-8")


def test_missing_required_fields():
    data = sample()
    data["meta"]["title"] = ""
    del data["world"]["summary"]
    res = bible.validate(data)
    assert not res.ok
    joined = "\n".join(res.errors)
    assert "meta.title" in joined and "world.summary" in joined


def test_duplicate_chapter_index():
    data = sample()
    data["stages"][0]["arcs"][1]["chapters"][0]["index"] = 1
    res = bible.validate(data)
    assert any("重复" in e for e in res.errors)


def test_non_contiguous_chapters():
    data = sample()
    data["stages"][0]["arcs"][1]["chapters"][1]["index"] = 9
    res = bible.validate(data)
    assert any("连续" in e for e in res.errors)


def test_bad_role_and_duplicate_ids():
    data = sample()
    data["characters"][0]["role"] = "hero"
    data["characters"][1]["id"] = data["characters"][0]["id"]
    res = bible.validate(data)
    assert any("role" in e for e in res.errors)
    assert any("characters[1].id 重复" in e for e in res.errors)


def test_target_chapters_mismatch_is_warning():
    data = copy.deepcopy(sample())
    data["meta"]["target_chapters"] = 120
    res = bible.validate(data)
    assert res.ok
    assert any("target_chapters" in w for w in res.warnings)


def test_roundtrip_dump(tmp_path):
    data = sample()
    out = tmp_path / "b.yaml"
    bible.dump(data, out)
    assert bible.load(out) == data
