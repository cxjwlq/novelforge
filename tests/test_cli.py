import json
from pathlib import Path

from novelforge import cli


def test_init_status_lock_flow(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NOVELFORGE_HOME", str(tmp_path))
    assert cli.main(["init", "我的书"]) == 0
    assert cli.main(["lock", "我的书"]) == 0
    capsys.readouterr()  # 清掉前面的输出，只留 JSON
    assert cli.main(["status", "我的书", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["name"] == "我的书"
    assert data["stage"] == "locked"


def test_demo_runs_end_to_end(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NOVELFORGE_HOME", str(tmp_path))
    assert cli.main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "done (5/5)" in out
    drafts = list((tmp_path / "workspaces" / "demo" / "drafts").glob("*.md"))
    assert len(drafts) == 5


def test_validate_bad_file_returns_2(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("schema_version: 1\nmeta: {}\n", encoding="utf-8")
    assert cli.main(["validate", str(bad)]) == 2
    assert "校验失败" in capsys.readouterr().out


def test_unknown_workspace_returns_1(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NOVELFORGE_HOME", str(tmp_path))
    assert cli.main(["status", "不存在"]) == 1
