from datetime import datetime, timedelta, timezone

import pytest

from radar.main import process_cycle
from radar.models import Mission

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
WEBHOOK = "https://discord.com/api/webhooks/123456789012345678/test_token"


def mission(mid, name="Quest", start="2026-12-22T11:00:00Z", end="2026-12-23T00:00:00Z"):
    return Mission(
        mid,
        name,
        reward="200 Orbs",
        url=f"https://discord.com/quests/{mid}",
        starts_at=start,
        expires_at=end,
    )


def test_initial_install_seeds_baseline_without_sending(tmp_path):
    sent = []
    state = {"missions": {}, "initialized": False}
    stats = process_cycle(
        [mission("old-1"), mission("old-2")],
        state,
        tmp_path / "state.json",
        notifications_enabled=True,
        webhook_url=WEBHOOK,
        role_id="123",
        now=NOW,
        sender=lambda *args: sent.append(args) or True,
    )
    assert stats["baseline"] == 2
    assert sent == []


def test_legacy_false_backlog_is_migrated_and_never_replayed(tmp_path):
    sent = []
    state = {"missions": {"old": {"name": "Old", "notified": False}}}
    process_cycle(
        [mission("old", "Old")],
        state,
        tmp_path / "state.json",
        notifications_enabled=True,
        webhook_url=WEBHOOK,
        role_id="123",
        now=NOW,
        sender=lambda *args: sent.append(args) or True,
    )
    assert sent == []
    assert state["missions"]["old"]["notification_status"] == "legacy_seen"


def test_only_new_active_missions_send_once_and_expired_are_suppressed(tmp_path):
    sent = []
    state = {"initialized": True, "missions": {"known": {"notified": False}}}
    feed = [
        mission("known"),
        mission("new"),
        mission("expired", start="2026-12-20T00:00:00Z", end="2026-12-21T00:00:00Z"),
        mission("future", start="2026-12-22T12:30:00Z", end="2026-12-23T00:00:00Z"),
        Mission("no-dates", "Unverifiable", url="https://discord.com/quests/no-dates"),
    ]
    sender = lambda url, item, role: sent.append(item.mission_id) or True
    process_cycle(
        feed, state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW, sender=sender,
    )
    assert sent == ["new"]
    assert state["missions"]["new"]["notification_status"] == "sent"
    assert state["missions"]["expired"]["notification_status"] == "suppressed_expired"
    assert state["missions"]["future"]["notification_status"] == "pending_start"
    assert state["missions"]["no-dates"]["notification_status"] == "suppressed_unverifiable"
    process_cycle(
        feed, state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW + timedelta(minutes=15), sender=sender,
    )
    assert sent == ["new"]


def test_future_campaign_sends_once_when_it_starts(tmp_path):
    sent = []
    state = {"initialized": True, "missions": {}}
    upcoming = mission("future", start="2026-12-22T12:15:00Z", end="2026-12-23T00:00:00Z")
    sender = lambda url, item, role: sent.append(item.mission_id) or True
    process_cycle(
        [upcoming], state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW, sender=sender,
    )
    assert sent == []
    process_cycle(
        [upcoming], state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW + timedelta(minutes=15), sender=sender,
    )
    assert sent == ["future"]
    process_cycle(
        [upcoming], state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW + timedelta(minutes=30), sender=sender,
    )
    assert sent == ["future"]


def test_disabled_delivery_never_calls_sender_or_replays_later(tmp_path):
    sent = []
    state = {"initialized": True, "missions": {}}
    fresh = mission("fresh")
    sender = lambda *args: sent.append(args) or True
    process_cycle(
        [fresh], state, tmp_path / "state.json", notifications_enabled=False,
        webhook_url="", role_id="123", now=NOW, sender=sender,
    )
    assert sent == []
    assert state["missions"]["fresh"]["notification_status"] == "suppressed_notifications_disabled"
    process_cycle(
        [fresh], state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW + timedelta(minutes=15), sender=sender,
    )
    assert sent == []


def test_failed_delivery_is_terminal_and_not_retried_next_cycle(tmp_path):
    calls = []
    state = {"initialized": True, "missions": {}}
    fresh = mission("fresh")
    sender = lambda *args: calls.append(1) or False
    process_cycle(
        [fresh], state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW, sender=sender,
    )
    process_cycle(
        [fresh], state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW + timedelta(minutes=15), sender=sender,
    )
    assert len(calls) == 1
    assert state["missions"]["fresh"]["notification_status"] == "delivery_failed"


def test_future_campaign_seen_a_day_early_can_send_when_it_starts(tmp_path):
    sent = []
    state = {"initialized": True, "missions": {}}
    upcoming = mission("scheduled", start="2026-12-23T12:00:00Z", end="2026-12-28T00:00:00Z")
    sender = lambda url, item, role: sent.append(item.mission_id) or True
    process_cycle(
        [upcoming], state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=NOW, sender=sender,
    )
    assert sent == []
    activation = datetime(2026, 12, 23, 12, 15, tzinfo=timezone.utc)
    process_cycle(
        [upcoming], state, tmp_path / "state.json", notifications_enabled=True,
        webhook_url=WEBHOOK, role_id="123", now=activation, sender=sender,
    )
    assert sent == ["scheduled"]


def test_invalid_webhook_fails_closed_before_state_mutation(tmp_path):
    state = {"initialized": True, "missions": {}}
    with pytest.raises(ValueError, match="DISCORD_WEBHOOK_URL"):
        process_cycle(
            [mission("new")],
            state,
            tmp_path / "state.json",
            notifications_enabled=True,
            webhook_url="",
            role_id="123",
            now=NOW,
            sender=lambda *args: True,
        )
    assert state["missions"] == {}
    assert not (tmp_path / "state.json").exists()


def test_delivery_batch_is_capped(tmp_path):
    sent = []
    state = {"initialized": True, "missions": {}}
    feed = [mission(f"quest-{index}") for index in range(8)]
    process_cycle(
        feed,
        state,
        tmp_path / "state.json",
        notifications_enabled=True,
        webhook_url=WEBHOOK,
        role_id="123",
        now=NOW,
        sender=lambda url, item, role: sent.append(item.mission_id) or True,
        max_notifications_per_run=2,
    )
    assert len(sent) == 2
    assert sum(entry["notification_status"] == "pending_delivery" for entry in state["missions"].values()) == 6
