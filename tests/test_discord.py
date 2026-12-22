from types import SimpleNamespace

import requests

from radar.models import Mission
from radar.notifications import discord

WEBHOOK = "https://discord.com/api/webhooks/123456789012345678/test_token"


def test_role_ping_is_allowlisted(monkeypatch):
    captured = {}
    response = SimpleNamespace(status_code=204, text="", headers={})

    def fake_post(url, json, timeout):
        captured.update(json)
        return response

    monkeypatch.setattr(discord.requests, "post", fake_post)
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert discord.send_notification(WEBHOOK, mission, "1580414828269543486")
    assert "<@&1580414828269543486>" in captured["content"]
    assert captured["allowed_mentions"] == {"parse": [], "roles": ["1580414828269543486"]}
    assert "A NEW MISSION HAS EMERGED" in captured["content"]


def test_non_discord_webhook_is_rejected_without_network_call(monkeypatch):
    calls = []
    monkeypatch.setattr(discord.requests, "post", lambda *a, **k: calls.append(a))
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert not discord.send_notification("https://example.invalid/api/webhooks/1/token", mission, "123")
    assert calls == []


def test_webhook_url_validation_rejects_http_and_userinfo():
    assert not discord.is_valid_discord_webhook_url("http://discord.com/api/webhooks/123/token")
    assert not discord.is_valid_discord_webhook_url("https://user@discord.com/api/webhooks/123/token")
    assert discord.is_valid_discord_webhook_url(WEBHOOK)


def test_429_retry_respects_retry_after(monkeypatch):
    responses = [
        SimpleNamespace(status_code=429, text="rate limited", headers={}, json=lambda: {"retry_after": 1.25}),
        SimpleNamespace(status_code=204, text="", headers={}),
    ]
    sleeps = []
    monkeypatch.setattr(discord.requests, "post", lambda *a, **k: responses.pop(0))
    monkeypatch.setattr(discord.time, "sleep", lambda seconds: sleeps.append(seconds))
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert discord.send_notification(WEBHOOK, mission, "123")
    assert sleeps == [1.5]


def test_network_error_is_not_retried_to_avoid_duplicate(monkeypatch):
    calls = []

    def fail(*args, **kwargs):
        calls.append(1)
        raise requests.Timeout("ambiguous timeout")

    monkeypatch.setattr(discord.requests, "post", fail)
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert not discord.send_notification(WEBHOOK, mission, "123")
    assert len(calls) == 1
