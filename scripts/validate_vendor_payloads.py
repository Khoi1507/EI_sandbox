from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from jsonschema import Draft7Validator

sys.path.append(str(Path(__file__).parent.parent))

from vendor_schemas import get_vendor_payload_schema


def _iter_events(dataset_dir: Path, systems: List[str] | None) -> List[Dict[str, Any]]:
    all_systems = [
        "slack",
        "github",
        "clickup",
        "figma",
        "google_calendar",
        "google_docs",
        "notion",
        "hubspot",
        "excel",
        "xero",
        "gitlab",
    ]
    systems_to_load = systems if systems else all_systems

    events: List[Dict[str, Any]] = []
    for system in systems_to_load:
        p = dataset_dir / f"{system}_events.json"
        if not p.exists():
            continue
        with open(p, "r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict) and "events" in payload:
            events.extend(payload["events"])
        elif isinstance(payload, list):
            events.extend(payload)
    return events


def _validate_event(system: str, event_id: str, vendor_payload: Any) -> List[str]:
    schema = get_vendor_payload_schema(system)
    if not schema:
        return []

    validator = Draft7Validator(schema)
    errors = sorted(validator.iter_errors(vendor_payload), key=lambda e: e.path)
    msgs: List[str] = []
    for e in errors:
        path = ".".join(str(p) for p in e.path)
        loc = path if path else "<root>"
        msgs.append(f"{system}:{event_id}:{loc}: {e.message}")
    return msgs


def validate_dataset(dataset_dir: Path, systems: List[str] | None) -> Tuple[int, List[str]]:
    events = _iter_events(dataset_dir, systems)

    total_checked = 0
    all_errors: List[str] = []

    for ev in events:
        system = ev.get("system")
        if not system:
            continue

        vendor_payload = ev.get("vendor_payload")
        if vendor_payload is None:
            continue

        total_checked += 1
        all_errors.extend(_validate_event(system, ev.get("id", "<missing-id>"), vendor_payload))

    return total_checked, all_errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate dataset vendor_payload fields against pinned JSON Schemas")
    parser.add_argument("--dataset-dir", default="dataset_by_system", help="Path to dataset_by_system directory")
    parser.add_argument(
        "--systems",
        default="",
        help="Comma-separated systems to validate (default: all)",
    )
    args = parser.parse_args()

    dataset_dir = Path(args.dataset_dir)
    systems = [s.strip() for s in args.systems.split(",") if s.strip()] if args.systems else None

    total_checked, errors = validate_dataset(dataset_dir, systems)

    print(f"Checked vendor_payload for {total_checked} events")
    if errors:
        print(f"FAILED: {len(errors)} schema violations")
        for msg in errors[:200]:
            print(msg)
        if len(errors) > 200:
            print(f"... truncated (showing 200/{len(errors)})")
        return 1

    print("OK: no schema violations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
