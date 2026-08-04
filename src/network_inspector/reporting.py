"""Persist human-readable command output and machine-readable summaries."""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from network_inspector.models import DeviceResult


def write_report(output_root: Path, results: list[DeviceResult], archive: bool = False) -> Path:
    """Write one deterministic report directory and optionally archive it."""
    run_directory = output_root / datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%SZ")
    run_directory.mkdir(parents=True, exist_ok=False)
    for result in results:
        _write_device_result(run_directory, result)
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "succeeded": sum(result.succeeded for result in results),
        "failed": sum(not result.succeeded for result in results),
        "devices": [asdict(result) for result in results],
    }
    (run_directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    if archive:
        shutil.make_archive(str(run_directory), "zip", run_directory)
    return run_directory


def _write_device_result(run_directory: Path, result: DeviceResult) -> None:
    device_directory = run_directory / _safe_name(result.device)
    device_directory.mkdir()
    content = [f"Device: {result.device}", f"Host: {result.host}", f"Succeeded: {result.succeeded}"]
    if result.error:
        content.append(f"Connection error: {result.error}")
    for command in result.commands:
        content.extend(("", f"$ {command.command}", command.output or f"ERROR: {command.error or 'no output'}"))
    (device_directory / "commands.txt").write_text("\n".join(content) + "\n", encoding="utf-8")


def _safe_name(name: str) -> str:
    """Keep report paths portable while preserving readable device names."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._") or "device"
