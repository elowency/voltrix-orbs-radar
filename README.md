# VOLTRIX ORBS RADAR

### Global Discord Quests & Rewards Monitoring System

VOLTRIX ORBS RADAR monitors Discord Quest opportunities and announces newly discovered, currently active campaigns. It is an independent project, not an official Discord product.

Project status: Under Development  
Notification language: English  
Monitoring frequency: Every 15 minutes  
Delivery: Discord webhook (disabled by default; explicit opt-in required)

## Notification policy

- Announce new mission IDs only. Metadata changes never create a notification.
- Never announce expired, not-yet-started, or date-unverified campaigns.
- Make one delivery attempt per mission ID. Existing IDs from legacy state are treated as seen; the old backlog is never replayed.
- Revalidate start and expiry timestamps immediately before any send.
- Mention only the configured @UV role (1580414828269543486) using an explicit allowed_mentions allowlist.
- Make the mission title a direct link to https://discord.com/quests/<quest_id>.
- Display country names only when valid country codes are supplied. INCLUDE and EXCLUDE markers are ignored. Unknown availability is omitted, never inferred to be global.
- No update, expiration, completion, or periodic repost notifications.
- Limit delivery to at most five missions per run by default; the limit can be configured from 1 to 20.

## Source authorization and attribution

The project maintainer reports receiving direct authorization from DiscordQuest.com on December 22, 2026, to use its data for this project. Any use must stay within the scope and conditions of that authorization. Keep the authorization record available to project maintainers.

DiscordQuest.com is an independent third-party tracker and is not affiliated with or endorsed by Discord Inc. Quest availability and eligibility are controlled by Discord and campaign partners; a tracker listing does not guarantee that a quest will be available or claimable in a particular account.

The adapter uses the documented read-only API from DiscordQuest.com. It does not call Discord private endpoints and does not use Discord user tokens.

## Delivery safety

Discord delivery is disabled by default. The GitHub workflow enables it only when the repository variable RADAR_NOTIFICATIONS_ENABLED is set to the exact value true. The DISCORD_WEBHOOK_URL secret is injected into the monitoring step only while that switch is enabled.

Use a newly created webhook that has never been exposed publicly. A previously disclosed or revoked webhook must never be reused. Never commit webhook URLs or tokens. The sender accepts only canonical HTTPS Discord webhook URLs and allowlists only the configured role mention.

Ambiguous network failures are not retried to avoid duplicate messages. Explicit HTTP 429 responses are retried only when retry_after is 60 seconds or less, with a maximum of three retries. Delivery attempts are persisted before sending (at-most-once semantics), and a failed or ambiguous attempt is not automatically repeated.

## Data quality

- Both starts_at and expires_at must parse and satisfy starts_at < expires_at.
- A campaign is alertable only while starts_at <= now < expires_at.
- Future campaigns may wait briefly for their start; stale pending items are suppressed.
- All prior IDs from legacy state are migrated as seen; no old backlog is delivered.
- Country names are resolved from valid ISO alpha-2 country codes; no synthetic multi-region label is used.

## Development

Install dependencies with pip install -r requirements-dev.txt. Notifications are disabled by default in the local example and hosted workflow.

Run tests with python -m pytest -q and start one monitoring cycle with python -m radar.

## Persistent state

The GitHub Actions deployment stores the deduplication database in the dedicated radar-state branch. The persistent VM deployment stores the same database on its durable local volume. State restore validates the JSON structure and fails closed rather than silently replacing an unavailable state file. Never reset or manually edit the radar-state history.

## 24/7 persistent deployment

A persistent worker runtime and systemd deployment guide are available in [deploy/README.md](deploy/README.md). The recommended free compute target is an OCI Always Free VM, subject to regional capacity and Oracle's idle-instance reclamation policy. Do not enable the VM worker until the existing radar-state database has been migrated and GitHub Actions notification delivery has been disabled; running both senders at once can create duplicate alerts.

VOLTRIX ORBS RADAR — Mission Intelligence Network.
