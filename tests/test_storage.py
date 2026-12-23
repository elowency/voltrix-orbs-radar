from radar.storage.database import load_state, save_state

import pytest


def test_state_round_trip(tmp_path):
    path = tmp_path / "state.json"
    state = {"schema_version": 2, "initialized": True, "missions": {"x": {"name": "Quest"}}, "last_success": None}
    save_state(path, state)
    assert load_state(path) == state


def test_missing_state_starts_uninitialized(tmp_path):
    state = load_state(tmp_path / "missing.json")
    assert state["initialized"] is False
    assert state["missions"] == {}


def test_legacy_state_requires_migration(tmp_path):
    path = tmp_path / "legacy.json"
    path.write_text('{"missions": {"old": {"notified": false}}}', encoding="utf-8")
    state = load_state(path)
    assert state["initialized"] is False
    assert "old" in state["missions"]


@pytest.mark.parametrize("contents", ["{broken", "[]", '{"missions": []}', '{"initialized": true}'])
def test_corrupt_or_invalid_state_fails_closed(tmp_path, contents):
    path = tmp_path / "state.json"
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(RuntimeError, match="refusing to reset deduplication history"):
        load_state(path)
