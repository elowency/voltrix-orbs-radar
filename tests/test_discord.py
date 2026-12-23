from types import SimpleNamespace

import requests

from radar.models import Mission
from radar.notifications import discord

WEBHOOK = "https://discord.com/api/webhooks/123456789012345678/test_token"


def test_role_ping_is_allowlisted(monkeypatch):
    captured = {}
    response = SimpleNamespace(status_code=204, text="", headers={})

    def fake_post(url, json, timeout, allow_redirects=None):
        captured["json"] = json
        captured["allow_redirects"] = allow_redirects
        return response

    monkeypatch.setattr(discord.requests, "post", fake_post)
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert discord.send_notification(WEBHOOK, mission, "1580414828269543486")
    assert "<@&1580414828269543486>" in captured["json"]["content"]
    assert captured["json"]["allowed_mentions"] == {"parse": [], "roles": ["1580414828269543486"]}
    assert "A NEW MISSION HAS EMERGED" in captured["json"]["content"]
    assert captured["allow_redirects"] is False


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


def test_redirect_response_is_not_followed_or_retried(monkeypatch, caplog):
    calls = []
    response = SimpleNamespace(status_code=302, text="", headers={"Location": "https://example.invalid/leak"})

    def fake_post(*args, **kwargs):
        calls.append(kwargs)
        return response

    monkeypatch.setattr(discord.requests, "post", fake_post)
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")

    assert not discord.send_notification(WEBHOOK, mission, "123")
    assert len(calls) == 1
    assert calls[0]["allow_redirects"] is False
    assert "redirect response (302)" in caplog.text
    assert "test_token" not in caplog.text


def test_network_error_is_not_retried_and_secret_is_not_logged(monkeypatch, caplog):
    calls = []

    def fail(*args, **kwargs):
        calls.append(1)
        raise requests.Timeout(f"ambiguous timeout for {WEBHOOK}")

    monkeypatch.setattr(discord.requests, "post", fail)
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert not discord.send_notification(WEBHOOK, mission, "123")
    assert len(calls) == 1
    assert "test_token" not in caplog.text
    assert "123456789012345678" not in caplog.text
    assert "Timeout" in caplog.text


def test_http_error_does_not_log_response_body(monkeypatch, caplog):
    response = SimpleNamespace(
        status_code=400,
        text=f"bad request; leaked value {WEBHOOK}",
        headers={},
    )
    monkeypatch.setattr(discord.requests, "post", lambda *a, **k: response)
    mission = Mission("123", "Quest", url="https://discord.com/quests/123")
    assert not discord.send_notification(WEBHOOK, mission, "123")
    assert "test_token" not in caplog.text
    assert "bad request" not in caplog.text
    assert "HTTP 400" in caplog.text


def test_webhook_validation_reason_is_specific_and_never_echoes_secret():
    secret = "secret_token_with+unsupported"
    reason = discord.discord_webhook_validation_reason(
        f"https://discord.com/api/webhooks/123456789012345678/{secret}"
    )
    assert reason == "token_missing_or_unsupported_characters"
    assert secret not in reason


def test_webhook_validation_reason_classifies_common_url_errors():
    assert discord.discord_webhook_validation_reason("") == "missing_or_empty"
    assert discord.discord_webhook_validation_reason(
        "http://discord.com/api/webhooks/123/token"
    ) == "scheme_not_https"
    assert discord.discord_webhook_validation_reason(
        "https://example.com/api/webhooks/123/token"
    ) == "host_not_discord_webhook_domain:example.com"
    assert discord.discord_webhook_validation_reason(
        "https://discordapp.com/api/webhooks/123/token"
    ) == "valid"
    assert discord.discord_webhook_validation_reason(
        "https://canary.discord.com/api/webhooks/123/token"
    ) == "valid"
    assert discord.discord_webhook_validation_reason(
        "https://ptb.discord.com/api/webhooks/123/token"
    ) == "valid"
    assert discord.discord_webhook_validation_reason(
        "https://discord.com/api/webhooks/not-a-number/token"
    ) == "webhook_id_not_numeric"
    assert discord.discord_webhook_validation_reason(
        "https://discord.com/api/webhooks/123/token?thread_id=456"
    ) == "unsupported_query"
    assert discord.discord_webhook_validation_reason(WEBHOOK) == "valid"
