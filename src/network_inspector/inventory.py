"""Load and validate YAML inventory data."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from network_inspector.models import Device

_ENVIRONMENT_VALUE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
_DEVICE_KEYS = {
    "name", "host", "group", "enabled", "device_type", "username", "password",
    "protocol", "port", "timeout", "secret", "inspection_commands", "backup_command",
}


class InventoryError(ValueError):
    """Raised when inventory cannot be loaded or does not meet the schema."""


def load_inventory(path: Path) -> list[Device]:
    """Return enabled, fully-resolved devices from a YAML inventory file."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError as error:
        raise InventoryError(f"Inventory file not found: {path}") from error
    except yaml.YAMLError as error:
        raise InventoryError(f"Invalid YAML in {path}: {error}") from error

    if not isinstance(data, Mapping):
        raise InventoryError("Inventory root must be a mapping.")
    _reject_unknown_keys(data, {"defaults", "groups", "devices"}, "inventory")

    defaults = _mapping(data.get("defaults", {}), "defaults")
    groups = _mapping(data.get("groups", {}), "groups")
    devices = data.get("devices")
    if not isinstance(devices, list) or not devices:
        raise InventoryError("'devices' must be a non-empty list.")

    resolved: list[Device] = []
    names: set[str] = set()
    for index, raw_device in enumerate(devices, start=1):
        context = f"devices[{index}]"
        device = _mapping(raw_device, context)
        _reject_unknown_keys(device, _DEVICE_KEYS, context)
        if device.get("enabled", True) is False:
            continue

        group_name = device.get("group")
        if not isinstance(group_name, str) or not group_name:
            raise InventoryError(f"{context}.group must name a group.")
        group = groups.get(group_name)
        if group is None:
            raise InventoryError(f"{context} refers to unknown group '{group_name}'.")
        group = _mapping(group, f"groups.{group_name}")
        _reject_unknown_keys(group, _DEVICE_KEYS - {"name", "host", "group", "enabled"}, f"groups.{group_name}")

        values = _expand_environment({**defaults, **group, **device})
        result = _device_from_values(values, context)
        if result.name in names:
            raise InventoryError(f"Device names must be unique: '{result.name}'.")
        names.add(result.name)
        resolved.append(result)

    return resolved


def _mapping(value: Any, context: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise InventoryError(f"{context} must be a mapping.")
    return value


def _reject_unknown_keys(values: Mapping[str, Any], allowed: set[str], context: str) -> None:
    unknown = set(values) - allowed
    if unknown:
        raise InventoryError(f"Unknown key(s) in {context}: {', '.join(sorted(unknown))}.")


def _expand_environment(value: Any) -> Any:
    """Recursively replace ${NAME}; missing variables make validation fail early."""
    if isinstance(value, Mapping):
        return {key: _expand_environment(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_expand_environment(item) for item in value]
    if not isinstance(value, str):
        return value

    def replace(match: re.Match[str]) -> str:
        variable = match.group(1)
        try:
            return os.environ[variable]
        except KeyError as error:
            raise InventoryError(f"Environment variable '{variable}' is not set.") from error

    return _ENVIRONMENT_VALUE.sub(replace, value)


def _device_from_values(values: Mapping[str, Any], context: str) -> Device:
    required = ("name", "host", "device_type", "username", "password")
    missing = [key for key in required if not isinstance(values.get(key), str) or not values[key]]
    if missing:
        raise InventoryError(f"{context} is missing required value(s): {', '.join(missing)}.")

    protocol = values.get("protocol", "ssh")
    if protocol not in {"ssh", "telnet"}:
        raise InventoryError(f"{context}.protocol must be 'ssh' or 'telnet'.")
    port = values.get("port")
    if port is not None and (not isinstance(port, int) or not 1 <= port <= 65535):
        raise InventoryError(f"{context}.port must be an integer between 1 and 65535.")
    timeout = values.get("timeout", 15)
    if not isinstance(timeout, int) or timeout <= 0:
        raise InventoryError(f"{context}.timeout must be a positive integer.")
    commands = values.get("inspection_commands", [])
    if not isinstance(commands, list) or not all(isinstance(command, str) and command for command in commands):
        raise InventoryError(f"{context}.inspection_commands must be a list of non-empty strings.")
    backup = values.get("backup_command")
    if backup is not None and (not isinstance(backup, str) or not backup):
        raise InventoryError(f"{context}.backup_command must be a non-empty string.")

    return Device(
        name=values["name"], host=values["host"], device_type=values["device_type"],
        username=values["username"], password=values["password"], protocol=protocol,
        port=port, timeout=timeout, secret=values.get("secret"),
        inspection_commands=tuple(commands), backup_command=backup,
    )
