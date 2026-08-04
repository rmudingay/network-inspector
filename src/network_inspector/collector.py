"""Collect inspection and backup command output from network devices."""

from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor

from network_inspector.models import CommandResult, Device, DeviceResult


def collect(devices: Iterable[Device], action: str, workers: int) -> list[DeviceResult]:
    """Run requested work concurrently and retain inventory order in the result."""
    selected = list(devices)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(lambda device: collect_device(device, action), selected))


def collect_device(device: Device, action: str) -> DeviceResult:
    """Connect once and execute all selected commands for a device."""
    commands = _commands_for(device, action)
    if not commands:
        return DeviceResult(device.name, device.host, True)

    connection = None
    try:
        connection = _connect(device)
        if device.secret:
            connection.enable()
        results = tuple(_run_command(connection, command) for command in commands)
        return DeviceResult(device.name, device.host, not any(item.error for item in results), results)
    except Exception as error:  # Netmiko exposes several transport-specific errors.
        return DeviceResult(device.name, device.host, False, error=str(error))
    finally:
        if connection is not None:
            connection.disconnect()


def _commands_for(device: Device, action: str) -> tuple[str, ...]:
    commands: list[str] = []
    if action in {"inspect", "all"}:
        commands.extend(device.inspection_commands)
    if action in {"backup", "all"} and device.backup_command:
        commands.append(device.backup_command)
    return tuple(commands)


def _connect(device: Device):
    """Import Netmiko lazily so inventory validation needs no device libraries."""
    try:
        from netmiko import ConnectHandler
    except ImportError as error:
        raise RuntimeError("Netmiko is required for collection. Install project dependencies.") from error

    parameters = {
        "device_type": device.device_type + ("_telnet" if device.protocol == "telnet" else ""),
        "host": device.host,
        "username": device.username,
        "password": device.password,
        "port": device.port or (23 if device.protocol == "telnet" else 22),
        "conn_timeout": device.timeout,
    }
    if device.secret:
        parameters["secret"] = device.secret
    return ConnectHandler(**parameters)


def _run_command(connection, command: str) -> CommandResult:
    try:
        return CommandResult(command=command, output=connection.send_command(command))
    except Exception as error:
        return CommandResult(command=command, error=str(error))
