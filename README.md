## 24/7 persistent deployment

A persistent worker runtime and systemd deployment guide are available in [deploy/README.md](deploy/README.md). The recommended free compute target is an OCI Always Free VM, subject to regional capacity and Oracle's idle-instance reclamation policy. Do not enable the VM worker until the existing `radar-state` database has been migrated and GitHub Actions notification delivery has been disabled; running both senders at once can create duplicate alerts.

VOLTRIX ORBS RADAR — Mission Intelligence Network.
