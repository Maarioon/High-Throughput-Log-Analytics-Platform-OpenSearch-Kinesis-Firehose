import base64
import json

from firehose.indexing import error_spike, index_name
from firehose.transform import lambda_handler


def rec(i, obj):
    raw = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
    return {"recordId": str(i), "data": base64.b64encode(raw).decode()}


def test_contract_preserves_ids_and_statuses():
    out = lambda_handler({"records": [rec(1, {"status": 503, "path": "/a"}), rec(2, b"not json"), rec(3, {"path": "/healthz", "status": 200})]})["records"]
    assert [(r["recordId"], r["result"]) for r in out] == [("1", "Ok"), ("2", "ProcessingFailed"), ("3", "Dropped")]
    ok = json.loads(base64.b64decode(out[0]["data"]))
    assert ok["status_class"] == "5xx" and base64.b64decode(out[0]["data"]).endswith(b"\n")
    assert out[1]["data"] == rec(2, b"not json")["data"]            # failed record is passed through unchanged for the backup


def test_non_object_json_fails():
    assert lambda_handler({"records": [rec(1, [1, 2])]})["records"][0]["result"] == "ProcessingFailed"


def test_index_name_and_spike():
    assert index_name(1_700_000_000) == "logs-2023-11-14"
    assert error_spike([5, 6, 5, 4, 5, 90])
    assert not error_spike([5, 6, 5, 4, 5, 12]) and not error_spike([1, 2])
