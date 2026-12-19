"""Kinesis Firehose transformation: returns one result per input record."""
from __future__ import annotations

import base64
import json


def transform_record(rec: dict) -> dict:
    rid = rec["recordId"]
    try:
        payload = json.loads(base64.b64decode(rec["data"]).decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("payload must be a JSON object")
    except (ValueError, UnicodeDecodeError):
        return {"recordId": rid, "result": "ProcessingFailed", "data": rec["data"]}
    if payload.get("path") == "/healthz":
        return {"recordId": rid, "result": "Dropped", "data": rec["data"]}
    payload["status_class"] = f"{int(payload.get('status', 0)) // 100}xx"
    payload["pipeline"] = "firehose-v1"
    data = base64.b64encode((json.dumps(payload) + "\n").encode()).decode()
    return {"recordId": rid, "result": "Ok", "data": data}


def lambda_handler(event, context=None):
    return {"records": [transform_record(r) for r in event["records"]]}
