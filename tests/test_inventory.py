from pathlib import Path

import pytest

from network_inspector.inventory import InventoryError, load_inventory


def test_inventory_merges_defaults_group_and_device(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NETOPS_PASSWORD", "secret")
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(
        """\
defaults:
  username: automation
  password: "${NETOPS_PASSWORD}"
  timeout: 10
groups:
  switches:
    device_type: cisco_ios
    inspection_commands: [show version]
devices:
  - name: edge-01
    host: 192.0.2.1
    group: switches
    port: 2222
""",
        encoding="utf-8",
    )

    [device] = load_inventory(inventory)

    assert device.name == "edge-01"
    assert device.password == "secret"
    assert device.port == 2222
    assert device.inspection_commands == ("show version",)


def test_missing_environment_variable_is_an_inventory_error(tmp_path: Path) -> None:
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
    password: "${MISSING_NETOPS_PASSWORD}"
""",
        encoding="utf-8",
    )

    with pytest.raises(InventoryError, match="MISSING_NETOPS_PASSWORD"):
        load_inventory(inventory)
