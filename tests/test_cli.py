from pathlib import Path

from network_inspector.cli import main


def test_dry_run_does_not_require_netmiko(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(
        """\
groups:
  switches:
    device_type: cisco_ios
devices:
  - name: edge-01
    host: 192.0.2.1
    group: switches
    username: automation
    password: secret
""",
        encoding="utf-8",
    )

    assert main(["--inventory", str(inventory), "--dry-run"]) == 0
