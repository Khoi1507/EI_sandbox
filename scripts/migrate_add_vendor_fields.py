from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.append(str(Path(__file__).parent.parent))

from parsers import ParserFactory


def _vendor_info(system: str, data: Any) -> Dict[str, Any]:
    vendor: Dict[str, Any] = {
        "name": system,
        "version": "latest",
        "contract": "api",
        "event_type": None,
    }

    if system == "slack":
        vendor["contract"] = "events_api"
        vendor["event_type"] = isinstance(data, dict) and data.get("type")
    elif system == "github":
        vendor["contract"] = "webhook"
        vendor["event_type"] = "push" if isinstance(data, dict) and "commits" in data else None
    elif system == "gitlab":
        vendor["contract"] = "webhook"
        vendor["event_type"] = isinstance(data, dict) and data.get("object_kind")
    elif system == "clickup":
        vendor["contract"] = "webhook"
        vendor["event_type"] = isinstance(data, dict) and data.get("event")
    elif system == "figma":
        vendor["contract"] = "webhooks_v2"
        vendor["event_type"] = isinstance(data, dict) and data.get("event_type")
    elif system == "notion":
        vendor["contract"] = "api"
        if isinstance(data, dict):
            vendor["version"] = data.get("api_version", "2025-09-03")
            vendor["event_type"] = data.get("object")
    elif system == "google_calendar":
        vendor["contract"] = "api"
        vendor["event_type"] = isinstance(data, dict) and data.get("kind")
    elif system == "google_docs":
        vendor["contract"] = "synthetic"
        vendor["event_type"] = isinstance(data, dict) and data.get("system_specific")
    elif system == "excel":
        vendor["contract"] = "synthetic"
        vendor["event_type"] = isinstance(data, dict) and data.get("system_specific")
    elif system == "hubspot":
        vendor["contract"] = "webhook"
        vendor["event_type"] = "contact.propertyChange"
    elif system == "xero":
        vendor["contract"] = "webhook"
        vendor["event_type"] = "events"

    return vendor


def _hubspot_vendor_payload(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    dt_local = datetime.fromisoformat(event["timestamp"].replace("+11:00", ""))
    dt_utc = (dt_local - timedelta(hours=11)).replace(tzinfo=timezone.utc)
    occurred_at_ms = int(dt_utc.timestamp() * 1000)

    return [
        {
            "eventId": int(abs(hash(event.get("id", ""))) % 3000000000) + 1000000000,
            "subscriptionId": 25,
            "portalId": 33,
            "appId": 1160452,
            "occurredAt": occurred_at_ms,
            "subscriptionType": "contact.propertyChange",
            "eventType": "contact.propertyChange",
            "attemptNumber": 0,
            "objectId": 1246965,
            "propertyName": "lifecyclestage",
            "propertyValue": "subscriber",
            "changeSource": "INTEGRATION",
        }
    ]


def _xero_vendor_payload(event: Dict[str, Any]) -> Dict[str, Any]:
    data = event.get("data") or {}
    activity_type = (data.get("activity_type") or "UPDATE").upper()

    if "INVOICE" in activity_type:
        event_category = "INVOICE"
    elif "PAYMENT" in activity_type:
        event_category = "PAYMENT"
    else:
        event_category = "INVOICE"

    if "CREATED" in activity_type:
        event_type = "CREATE"
    elif "DELETED" in activity_type:
        event_type = "DELETE"
    else:
        event_type = "UPDATE"

    dt_local = datetime.fromisoformat(event["timestamp"].replace("+11:00", ""))
    dt_utc = (dt_local - timedelta(hours=11)).replace(tzinfo=timezone.utc)
    event_date_utc = dt_utc.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]

    resource_id = data.get("invoice_id") or "00000000-0000-0000-0000-000000000000"
    resource_url = f"https://api.xero.com/api.xro/2.0/Invoices/{resource_id}"

    return {
        "events": [
            {
                "resourceUrl": resource_url,
                "resourceId": resource_id,
                "eventDateUtc": event_date_utc,
                "eventType": event_type,
                "eventCategory": event_category,
                "tenantId": "00000000-0000-0000-0000-000000000000",
            }
        ]
    }


def migrate_events_in_file(path: Path, write: bool) -> Tuple[int, int, int]:
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    if isinstance(payload, dict) and "events" in payload:
        events = payload["events"]
        container = "dict"
    elif isinstance(payload, list):
        events = payload
        container = "list"
    else:
        return 0, 0, 0

    updated_vendor = 0
    updated_payload = 0
    updated_ei = 0

    for ev in events:
        system = ev.get("system")
        if not system:
            continue

        data = ev.get("data")

        if "vendor" not in ev:
            ev["vendor"] = _vendor_info(system, data)
            updated_vendor += 1

        if "vendor_payload" not in ev:
            if system == "hubspot":
                ev["vendor_payload"] = _hubspot_vendor_payload(ev)
            elif system == "xero":
                ev["vendor_payload"] = _xero_vendor_payload(ev)
            else:
                ev["vendor_payload"] = data
            updated_payload += 1

        if "ei_normalized" not in ev:
            try:
                ae = ParserFactory.parse_event(ev)
                if ae:
                    ev["ei_normalized"] = ae.to_dict()
                    updated_ei += 1
            except Exception:
                pass

    if write:
        with open(path, "w", encoding="utf-8") as f:
            if container == "dict":
                json.dump(payload, f, indent=2)
            else:
                json.dump(events, f, indent=2)

    return updated_vendor, updated_payload, updated_ei


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill vendor/vendor_payload/ei_normalized fields into dataset events")
    parser.add_argument("--dataset-dir", default="dataset_by_system", help="Dataset directory")
    parser.add_argument(
        "--write",
        action="store_true",
        help="Actually write changes (default: dry run)",
    )
    args = parser.parse_args()

    dataset_dir = Path(args.dataset_dir)

    totals = {"vendor": 0, "vendor_payload": 0, "ei_normalized": 0}
    files = sorted(dataset_dir.glob("*_events.json"))

    for p in files:
        v, vp, en = migrate_events_in_file(p, write=args.write)
        totals["vendor"] += v
        totals["vendor_payload"] += vp
        totals["ei_normalized"] += en

    mode = "WRITE" if args.write else "DRY RUN"
    print(f"{mode}: Updated vendor={totals['vendor']}, vendor_payload={totals['vendor_payload']}, ei_normalized={totals['ei_normalized']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
