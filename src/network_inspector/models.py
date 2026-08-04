"""Immutable domain models used by inventory loading and collection."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Device:
    """A fully resolved device entry from the YAML inventory."""

    name: str
    host: str
    device_type: str
    username: str
    password: str
    protocol: str = "ssh"
    port: int | None = None
    timeout: int = 15
    secret: str | None = None
    inspection_commands: tuple[str, ...] = ()
    backup_command: str | None = None


@dataclass(frozen=True)
class CommandResult:
    """The outcome of executing a single command."""

    command: str
    output: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class DeviceResult:
    """The complete result for one device during a collection run."""

    device: str
    host: str
    succeeded: bool
    commands: tuple[CommandResult, ...] = ()
    error: str | None = None
