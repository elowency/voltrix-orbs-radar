from types import SimpleNamespace
import requests
from radar.models import Mission
from radar.notifications import discord

def test_role_ping_is_allowlisted(monkeypatch):
    captured = {}
    response = SimpleNamespace(status_code=204, text="", headers={})
    def fake_post(url, json, timeout):
        captured.update(json)
        return response
    monkeypatch.setattr(discord.requests, "post", fake_post)
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert discord.send_notification("https://example.invalid/webhook", mission, "1580414828269543486")
    assert "<@&1580414828269543486>" in captured["content"]
    assert captured["allowed_mentions"] == {"parse": [], "roles": ["1580414828269543486"]}
    assert "A NEW MISSION HAS EMERGED" in captured["content"]

def test_429_retry_respects_retry_after(monkeypatch):
    responses = [
        SimpleNamespace(status_code=429, text="rate limited", headers={}, json=lambda: {"retry_after": 1.25}),
        SimpleNamespace(status_code=204, text="", headers={}),
    ]
    sleeps = []
    monkeypatch.setattr(discord.requests, "post", lambda *a, **k: responses.pop(0))
    monkeypatch.setattr(discord.time, "sleep", lambda seconds: sleeps.append(seconds))
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert discord.send_notification("https://example.invalid/webhook", mission, "123")
    assert sleeps == [1.5]

def test_network_error_is_not_retried_to_avoid_duplicate(monkeypatch):
    calls = []
    def fail(*args, **kwargs):
        calls.append(1)
        raise requests.Timeout("ambiguous timeout")
    monkeypatch.setattr(discord.requests, "post", fail)
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert not discord.send_notification("https://example.invalid/webhook", mission, "123")
    assert len(calls) == 1
