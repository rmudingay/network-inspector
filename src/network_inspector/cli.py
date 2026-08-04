"""Argument parser and application boundary for Network Inspector."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from network_inspector.collector import collect
from network_inspector.inventory import InventoryError, load_inventory
from network_inspector.reporting import write_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Collect network inspection data and configuration backups.")
    parser.add_argument("-i", "--inventory", type=Path, default=Path("inventory.yaml"), help="YAML inventory path (default: inventory.yaml).")
    parser.add_argument("--action", choices=("inspect", "backup", "all"), default="all", help="Work to perform (default: all).")
    parser.add_argument("--device", action="append", default=[], metavar="NAME", help="Run only this device; repeat to select more.")
    parser.add_argument("--output", type=Path, default=Path("reports"), help="Report directory (default: reports).")
    parser.add_argument("--workers", type=_positive_integer, default=5, help="Concurrent devices (default: 5).")
    parser.add_argument("--archive", action="store_true", help="Create a ZIP archive of the report directory.")
    parser.add_argument("--dry-run", action="store_true", help="Validate and show selected devices without connecting.")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show diagnostic logging.")
    return parser


def main(arguments: list[str] | None = None) -> int:
    args = build_parser().parse_args(arguments)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s: %(message)s")
    try:
        devices = load_inventory(args.inventory)
    except InventoryError as error:
        logging.error("Inventory error: %s", error)
        return 2

    selected = [device for device in devices if not args.device or device.name in args.device]
    missing = set(args.device) - {device.name for device in selected}
    if missing:
        logging.error("Requested device(s) are not enabled in inventory: %s", ", ".join(sorted(missing)))
        return 2
    if not selected:
        logging.error("No enabled devices selected.")
        return 2
    if args.dry_run:
        for device in selected:
            logging.info("Would run %s against %s (%s)", args.action, device.name, device.host)
        return 0

    results = collect(selected, args.action, args.workers)
    report_path = write_report(args.output, results, args.archive)
    failures = sum(not result.succeeded for result in results)
    logging.info("Report written to %s (%s succeeded, %s failed).", report_path, len(results) - failures, failures)
    return 1 if failures else 0


def _positive_integer(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


if __name__ == "__main__":
    raise SystemExit(main())
