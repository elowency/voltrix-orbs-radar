from radar.storage.database import load_state, save_state


def test_state_round_trip(tmp_path):
    path = tmp_path / "state.json"
    state = {"missions": {"x": {"name": "Quest"}}, "last_success": None}
    save_state(path, state)
    assert load_state(path) == state
