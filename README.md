# VOLTRIX ORBS RADAR

### Global Discord Quests & Rewards Monitoring System

VOLTRIX ORBS RADAR monitors Discord Quest opportunities and is designed to announce newly discovered, currently active campaigns. It is an independent project, not an official Discord product.

Project status: Under Development  
Notification language: English  
Monitoring frequency: Every 15 minutes  
Delivery: Discord webhook (hard-disabled in the hosted workflow)

## Notification policy

- Announce new mission IDs only. Metadata changes never create a notification.
- Never announce expired, not-yet-started, or date-unverified campaigns.
- Make one delivery attempt per mission ID. Existing IDs from legacy state are treated as seen; the old backlog is never replayed.
- Revalidate start and expiry timestamps immediately before any send.
- Mention only the configured @UV role (1580414828269543486) using an explicit allowed_mentions allowlist.
- Make the mission title a direct link to https://discord.com/quests/<quest_id>.
- Display country names only when valid country codes are supplied. INCLUDE and EXCLUDE markers are ignored. Unknown availability is never inferred to be global.
- No update, expiration, completion, or periodic repost notifications.

## Safety defaults

Discord delivery is hard-locked OFF in the hosted workflow. The scheduled workflow does not receive the webhook secret and cannot post to Discord.

The webhook was revoked during testing. Do not add a replacement webhook until the alert format, source policy, and delivery behavior have been reviewed. Never reuse a webhook URL shared in chat or revoked. Never commit webhook URLs or tokens.

## Source use and current terms

The adapter uses the documented read-only API from DiscordQuest.com. The API documentation identifies endpoints for quest data and region mapping.

The current DiscordQuest Terms of Use (latest revision: December 17, 2026) prohibit abusive traffic, automated flooding, bypassing normal access to endpoints, and misrepresenting the tracker as an official Discord service. The current text does not contain the explicit redistribution prohibition that appeared in an older revision. These terms also state that quest availability and eligibility are controlled by Discord and campaign partners, and that a listing does not guarantee a quest will be available or claimable in a Discord account.

The hosted workflow remains safely disabled while we confirm the acceptable use of this source for public alert redistribution and complete delivery testing. This is a conservative project safeguard, not a claim that the current terms expressly ban redistribution. DiscordQuest.com is independent and is not affiliated with Discord Inc.

## Data quality and delivery safety

- Both starts_at and expires_at must parse and satisfy starts_at < expires_at.
- A campaign is alertable only while starts_at <= now < expires_at.
- Future campaigns may wait briefly for their start; stale pending items are suppressed.
- Ambiguous network failures are not retried. Explicit HTTP 429 responses are retried only after respecting Discord retry_after.
- Delivery attempts are persisted before sending to prevent automatic repost loops (at-most-once semantics).
- All prior IDs from legacy state are migrated as seen; no old backlog is delivered.

## Development

Install dependencies with pip install -r requirements-dev.txt. The local environment example and hosted workflow keep delivery disabled.
Run tests with python -m pytest -q and start the monitor with python -m radar.

## Persistent state

GitHub Actions stores the deduplication database in the dedicated radar-state branch. Do not edit it manually.

VOLTRIX ORBS RADAR — Mission Intelligence Network.
