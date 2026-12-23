from radar import worker


def test_worker_runs_cycle_then_waits_and_stops(monkeypatch):
    calls = []
    waits = []

    def fake_main():
        calls.append("cycle")
        worker.stop_event.set()
        return 0

    monkeypatch.setattr(worker, "main", fake_main)
    monkeypatch.setattr(worker.stop_event, "wait", lambda seconds: waits.append(seconds) or True)
    worker.stop_event.clear()
    worker.run_forever(900)
    assert calls == ["cycle"]
    assert waits == []


def test_worker_recovers_from_cycle_exception(monkeypatch):
    calls = []

    def fake_main():
        calls.append("cycle")
        if len(calls) == 1:
            raise RuntimeError("temporary failure")
        worker.stop_event.set()
        return 0

    monkeypatch.setattr(worker, "main", fake_main)
    monkeypatch.setattr(worker.stop_event, "wait", lambda seconds: False)
    worker.stop_event.clear()
    worker.run_forever(60)
    assert calls == ["cycle", "cycle"]
