# VOLTRIX ORBS RADAR

### Global Discord Quests & Rewards Monitoring System

**VOLTRIX ORBS RADAR** is an automated monitoring project designed to discover, track, verify, and report Discord Quests, Orbs opportunities, and other reward-based campaigns.

> **Project Status:** Under Development  
> **Version:** 1.0.0  
> **Monitoring Frequency:** Every 15 minutes  
> **Notification Language:** English

## Overview

The system collects mission information from compatible public data sources, identifies regional availability, detects changes, and delivers structured notifications through Discord Webhooks.

## Current Implementation

- Read-only integration with the documented DiscordQuest.com public API.
- Quest and region metadata normalization.
- Conservative regional classification (`GLOBAL`, `REGIONAL`, `MULTI-REGION`, `UNKNOWN`).
- Mission discovery and change detection.
- Discord webhook embeds.
- Persistent JSON state on a dedicated `radar-state` branch.
- Scheduled GitHub Actions execution every 15 minutes.
- No Discord user tokens or private Discord endpoints.

## Regional Availability

- **GLOBAL:** The source explicitly reports worldwide availability.
- **MULTI-REGION:** Multiple eligible country codes are reported.
- **REGIONAL:** A restricted country list is reported.
- **UNKNOWN:** Availability could not be established.

Country codes are shown as supplied by the source. Missing country data is never interpreted as global availability.

## Data Source

The initial adapter uses the public read-only API documented by [DiscordQuest.com](https://www.discordquest.com/document/):

- `https://api.discordquest.com/api/quests`
- `https://api.discordquest.com/api/regions`

DiscordQuest.com is an independent third-party tracker and is not Discord Inc. Source data may be incomplete or change. Review the provider's current [Terms of Use](https://discordquest.com/terms/) before publicly redistributing its content. VOLTRIX ORBS RADAR preserves source attribution and does not claim official Discord affiliation.

## Setup

1. Create a Discord incoming webhook for the destination channel.
2. In the GitHub repository, open **Settings → Secrets and variables → Actions**.
3. Add a repository secret named `DISCORD_WEBHOOK_URL` containing the webhook URL.
4. Open **Settings → Actions → General** and allow the workflow to read and write repository contents.
5. Open the **Actions** tab and enable workflows if GitHub prompts you.
6. Run **VOLTRIX ORBS RADAR** manually using **Run workflow** to test it.

The workflow stores its monitoring database in the `radar-state` branch. Do not edit that branch manually.

## Local Development

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements-dev.txt
copy .env.example .env
```

Set `DISCORD_WEBHOOK_URL` in `.env` before enabling live notifications, then run:

```bash
python -m radar
```

Never commit `.env` or webhook credentials.

## Project Structure

```text
.github/workflows/radar.yml
radar/
  sources/
  intelligence/
  notifications/
  storage/
  utils/
  models.py
  main.py
data/
tests/
requirements.txt
.env.example
.gitignore
README.md
```

## Roadmap

- [x] Create repository and project identity.
- [x] Implement initial public API source adapter.
- [x] Implement regional metadata normalization.
- [x] Implement mission discovery and duplicate prevention.
- [x] Implement Discord webhook notifications.
- [x] Implement persistent state workflow.
- [x] Add automated unit tests to the workflow.\n- [ ] Validate live API response against production data.
- [ ] Test webhook delivery in a private Discord channel.
- [ ] Add independent secondary data sources.
- [ ] Expand mission category and reward normalization.
- [ ] Release stable v1.0.0.

## Security

- Store webhook URLs in GitHub Actions Secrets.
- Never use personal Discord account tokens.
- Never commit private credentials.
- Use documented public interfaces and respect source terms.

---

**VOLTRIX ORBS RADAR — Global Mission Intelligence & Monitoring.**
