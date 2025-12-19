from __future__ import annotations

from typing import Any, Dict


VENDOR_PAYLOAD_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "slack": {
        "type": "object",
        "required": ["type", "team_id", "api_app_id", "event", "event_id", "event_time"],
        "properties": {
            "type": {"type": "string"},
            "team_id": {"type": "string"},
            "api_app_id": {"type": "string"},
            "event": {"type": "object"},
            "event_id": {"type": "string"},
            "event_time": {"type": "integer"},
        },
        "additionalProperties": True,
    },
    "github": {
        "type": "object",
        "required": ["ref", "before", "after", "repository", "sender", "commits"],
        "properties": {
            "ref": {"type": "string"},
            "before": {"type": "string"},
            "after": {"type": "string"},
            "repository": {"type": "object"},
            "sender": {"type": "object"},
            "commits": {"type": "array"},
        },
        "additionalProperties": True,
    },
    "gitlab": {
        "type": "object",
        "required": ["object_kind", "event_name", "ref", "before", "after", "project", "commits"],
        "properties": {
            "object_kind": {"type": "string"},
            "event_name": {"type": "string"},
            "ref": {"type": "string"},
            "before": {"type": "string"},
            "after": {"type": "string"},
            "project": {"type": "object"},
            "commits": {"type": "array"},
        },
        "additionalProperties": True,
    },
    "clickup": {
        "type": "object",
        "required": ["event", "task_id", "webhook_id"],
        "properties": {
            "event": {"type": "string"},
            "task_id": {"type": "string"},
            "webhook_id": {"type": "string"},
            "history_items": {"type": "array"},
        },
        "additionalProperties": True,
    },
    "figma": {
        "type": "object",
        "required": ["event_type", "passcode", "timestamp", "webhook_id"],
        "properties": {
            "event_type": {"type": "string"},
            "passcode": {"type": "string"},
            "timestamp": {"type": "string"},
            "webhook_id": {"type": "string"},
        },
        "additionalProperties": True,
    },
    "notion": {
        "type": "object",
        "required": ["object", "id", "created_time", "last_edited_time", "parent", "properties", "url"],
        "properties": {
            "object": {"type": "string"},
            "id": {"type": "string"},
            "created_time": {"type": "string"},
            "last_edited_time": {"type": "string"},
            "parent": {"type": "object"},
            "properties": {"type": "object"},
            "url": {"type": "string"},
        },
        "additionalProperties": True,
    },
    "hubspot": {
        "type": "array",
        "items": {
            "type": "object",
            "required": ["eventId", "subscriptionId", "portalId", "appId", "occurredAt", "attemptNumber", "objectId"],
            "properties": {
                "eventId": {"type": "integer"},
                "subscriptionId": {"type": "integer"},
                "portalId": {"type": "integer"},
                "appId": {"type": "integer"},
                "occurredAt": {"type": "integer"},
                "attemptNumber": {"type": "integer"},
                "objectId": {"type": "integer"},
                "eventType": {"type": "string"},
                "subscriptionType": {"type": "string"},
            },
            "additionalProperties": True,
        },
    },
    "xero": {
        "type": "object",
        "required": ["events"],
        "properties": {
            "events": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": [
                        "resourceUrl",
                        "resourceId",
                        "eventDateUtc",
                        "eventType",
                        "eventCategory",
                        "tenantId",
                    ],
                    "properties": {
                        "resourceUrl": {"type": "string"},
                        "resourceId": {"type": "string"},
                        "eventDateUtc": {"type": "string"},
                        "eventType": {"type": "string"},
                        "eventCategory": {"type": "string"},
                        "tenantId": {"type": "string"},
                    },
                    "additionalProperties": True,
                },
            }
        },
        "additionalProperties": True,
    },
}


def get_vendor_payload_schema(system: str) -> Dict[str, Any] | None:
    return VENDOR_PAYLOAD_SCHEMAS.get(system)
