from pathlib import Path

import pytest

from novelforge import bible
from novelforge import state

TEMPLATE = Path(__file__).resolve().parents[1] / "novelforge" / "templates" / "bible.yaml"


@pytest.fixture()
def bible_data():
    return bible.load(TEMPLATE)


def test_create_and_transition_flow(tmp_path, bible_data):
    ws = state.Workspace.create(tmp_path / "book", "测试书", bible_data)
    assert ws.state["stage"] == "draft"
    assert ws.state["chapters_total"] == 5

    ws.lock()
    assert ws.state["stage"] == "locked"

    ws.transition("writing", "writing_started")
    path = ws.write_chapter(1, "雨夜来客", "正文")
    assert path.exists()
    ws.write_chapter(2, "名单", "正文")
    assert ws.state["chapters_done"] == 2

    ws.transition("done", "finished")
    reloaded = state.Workspace.load(ws.root)
    assert reloaded.state["stage"] == "done"
    assert reloaded.state["chapters_done"] == 2


def test_illegal_transition_rejected(tmp_path, bible_data):
    ws = state.Workspace.create(tmp_path / "book", "测试书", bible_data)
    with pytest.raises(state.WorkspaceError, match="不允许"):
        ws.transition("done", "skip")


def test_cannot_write_before_writing(tmp_path, bible_data):
    ws = state.Workspace.create(tmp_path / "book", "测试书", bible_data)
    with pytest.raises(state.WorkspaceError, match="不能写章节"):
        ws.write_chapter(1, "x", "y")


def test_lock_rejects_invalid_bible(tmp_path, bible_data):
    bible_data["stages"][0]["arcs"][0]["chapters"][0]["outline"] = ""
    ws = state.Workspace.create(tmp_path / "book", "测试书", bible_data)
    with pytest.raises(state.WorkspaceError, match="校验"):
        ws.lock()
    assert ws.state["stage"] == "draft"


def test_create_refuses_existing_dir(tmp_path, bible_data):
    state.Workspace.create(tmp_path / "book", "测试书", bible_data)
    with pytest.raises(state.WorkspaceError, match="已存在"):
        state.Workspace.create(tmp_path / "book", "测试书", bible_data)
