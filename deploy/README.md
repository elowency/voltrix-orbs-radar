# Persistent 24/7 deployment

The recommended zero-compute-cost target is an Oracle Cloud Infrastructure (OCI) Always Free Linux VM. Unlike free web-app plans, a VM can run a real background process and retain its local state on disk. Free capacity is region-dependent, and OCI may reclaim instances it considers idle; this is not an uptime guarantee.

## Runtime design

- `python -m radar.worker` runs a scan immediately, then every 15 minutes (configurable).
- Cycles are sequential; a slow scan cannot overlap the next one.
- A failed API fetch does not stop the worker; the next cycle retries naturally.
- systemd starts the worker on boot and restarts it after an unexpected process exit.
- Deduplication state is stored at `data/state.json` on the VM's persistent boot volume.
- Keep GitHub Actions enabled during preparation. Do not run the VM worker with notifications enabled until the state handoff and scheduler cutover are performed.

## OCI VM preparation

1. Create an OCI account and provision an Ubuntu Linux VM using an Always Free eligible shape in your home region. The current Always Free allowance includes up to 2 OCPUs and 12 GB RAM on Ampere A1, or up to two AMD micro VMs. Capacity may be unavailable in some regions.
2. Keep the instance on an Always Free eligible shape and volume. Do not select paid shapes or resources.
3. Configure SSH access and update Ubuntu.
4. Install Python 3, venv, git, and the systemd service manager.
5. Clone this repository to `/opt/voltrix-orbs-radar`, create a dedicated `radar` user, and install `requirements.txt` into `.venv`.
6. Create `/etc/voltrix-orbs-radar.env` with mode 600. Set:
   - `RADAR_NOTIFICATIONS_ENABLED=true`
   - `DISCORD_WEBHOOK_URL=<new Discord webhook>`
   - `RADAR_UV_ROLE_ID=1580414828269543486`
   - `RADAR_MAX_NOTIFICATIONS_PER_RUN=5`
   - `RADAR_STATE_PATH=/opt/voltrix-orbs-radar/data/state.json`
   - `RADAR_LOG_LEVEL=INFO`
   - `RADAR_POLL_INTERVAL_SECONDS=900`
   - `HTTP_TIMEOUT_SECONDS=20`
7. Install this unit at `/etc/systemd/system/voltrix-orbs-radar.service`, then run `systemctl daemon-reload`. Do not enable/start it yet.

## Safe cutover — mandatory

The GitHub Actions scheduler and the VM must never send concurrently because they would have independent copies of the deduplication database.

1. In GitHub repository variables, set `RADAR_NOTIFICATIONS_ENABLED=false`. Wait for any currently running workflow to finish. This pauses webhook delivery while preserving the workflow's scan and state persistence.
2. Fetch the latest `data/state.json` from the `radar-state` branch and place it at `/opt/voltrix-orbs-radar/data/state.json` on the VM. Preserve it byte-for-byte; never initialize an empty state for cutover.
3. Verify the file is valid JSON and contains the existing `missions` map and `initialized: true`.
4. In GitHub Actions, disable the scheduled workflow (or remove its schedule trigger) before enabling VM delivery. Keep CI tests and manual diagnostics available.
5. Confirm the GitHub scheduler can no longer send. Then start and enable the systemd service.
6. Check logs and confirm the first VM cycle completes. Do not turn GitHub Actions notifications back on while the VM is active.

## Operations

- Status: `sudo systemctl status voltrix-orbs-radar`
- Logs: `sudo journalctl -u voltrix-orbs-radar -f`
- Restart: `sudo systemctl restart voltrix-orbs-radar`
- Stop: `sudo systemctl stop voltrix-orbs-radar`

Never commit the environment file, webhook URL, or state database to the public repository. Back up `data/state.json` securely before OS or VM maintenance.
