# Network Inspector

Network Inspector is a small Python toolkit for collecting health information
and configuration backups from network devices. It is inspired by the [ALE O&M
toolkit](https://github.com/DengShicong/Automation-with-ALE-Omniswitch), but replaces Excel with a version-controlled
YAML inventory and keeps the workflow deliberately simple.

The inventory is the source of truth: device details, groups, commands, and
connection defaults are reviewed and changed as code. Secrets stay outside the
repository and are supplied through environment variables.

## Install

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
```

## Configure the inventory

Copy the example and adapt it to your devices:

```bash
cp inventory.example.yaml inventory.yaml
export NETOPS_USERNAME=automation
export NETOPS_PASSWORD='use-a-secret-manager-in-production'
```

YAML values can reference environment variables using `${VARIABLE_NAME}`. A
missing variable is reported before any connection attempt is made.

`defaults`, the selected `group`, and each `device` are merged in that order.
This lets a group define a platform and backup command while a device overrides
only the values that differ. `inspection_commands` are replaced—not appended—at
a more specific level, which keeps the resulting command list unambiguous.

## Run

Validate the inventory and view the intended work without connecting:

```bash
network-inspector --inventory inventory.yaml --dry-run
```

Collect inspection data, configuration backups, or both:

```bash
network-inspector -i inventory.yaml --action inspect
network-inspector -i inventory.yaml --action backup --archive
network-inspector -i inventory.yaml --action all --workers 5
```

Limit a run to named devices and choose where reports are written:

```bash
network-inspector -i inventory.yaml --device core-switch-01 --output reports
```

The CLI returns a non-zero status when any selected device fails. The output
directory contains one folder per device, `summary.json`, and, with
`--archive`, a ZIP of the complete run.

## Inventory reference

Required per device:

- `name`: unique report-friendly name.
- `host`: IP address or DNS name.
- `group`: name defined under `groups`.

Required after defaults, group, and device values are merged:

- `device_type`: a [Netmiko device type](https://ktbyers.github.io/netmiko/PLATFORMS.html).
- `username` and `password` (normally environment-variable references).

Optional connection values are `protocol` (`ssh` or `telnet`), `port`,
`timeout`, and `secret`. Optional work values are `inspection_commands` (a list
of commands) and `backup_command` (one command). Set `enabled: false` to retain
a device in inventory but exclude it from normal runs.

## Design choices

- No Excel, pandas, FTP, TFTP, or email dependencies.
- No passwords stored in the repository.
- The package imports Netmiko only when a real collection is requested, so
  inventory validation and dry runs work without a network-device dependency.
- Each device is handled independently, making partial failures visible in the
  machine-readable summary instead of stopping the entire run.
