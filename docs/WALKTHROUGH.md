# Hands-on walkthrough: clean logs in flight, index them daily, and alert on 5xx spikes

Application logs pour in constantly. A common AWS design is: producers write to **Kinesis Data Firehose**, a **Lambda transformation** cleans and enriches each record, Firehose delivers to **Amazon OpenSearch** (one index per day), and an OpenSearch **monitor** alerts when server errors spike. This project contains the Lambda logic (`firehose/transform.py`), the index-naming and spike logic (`firehose/indexing.py`), and the monitor definition (`opensearch/monitor.json`), all small enough to test without AWS.

Time: about 60 minutes. Python 3.11+ for the logic. Firehose, OpenSearch and the monitor need an AWS lab account (OpenSearch domains cost money while running).

---

## The flow

```
app logs (JSON) -> Firehose -> Lambda transform (clean, drop health checks, add fields)
                            -> OpenSearch index logs-YYYY-MM-DD   (failures -> S3 backup)
OpenSearch monitor (every minute): too many 5xx in the last minute? -> alert
```

---

## Step 1. Tests

```powershell
git clone https://github.com/Maarioon/High-Throughput-Log-Analytics-Platform-OpenSearch-Kinesis-Firehose.git
cd High-Throughput-Log-Analytics-Platform-OpenSearch-Kinesis-Firehose
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

## Step 2. The transformation Lambda (`firehose/transform.py`)

Firehose sends a batch of records `{recordId, data}` (data is base64) and expects **exactly one result per record** with the same `recordId` and a `result` of `Ok`, `Dropped` or `ProcessingFailed`. `transform_record` does:

1. decode the base64 JSON; if it is not valid JSON or not a JSON **object**, return `ProcessingFailed` (Firehose sends it to the S3 error bucket instead of losing it);
2. if `path` is `/healthz`, return `Dropped` (health checks are noise and cost money to index);
3. otherwise add `status_class` (`status // 100` as `2xx`, `5xx`...) and `pipeline: firehose-v1`, and return it base64-encoded with a trailing newline, as `Ok`.

Real run on five records:

```text
1 Ok               {"path": "/api", "status": 503, "status_class": "5xx", "pipeline": "firehose-v1"}
2 Dropped          {"path": "/healthz", "status": 200}
3 ProcessingFailed not json
4 ProcessingFailed [1, 2]                      valid JSON but not an object
5 Ok               {"path": "/x", "status": "200", "status_class": "2xx", ...}   a string "200" is converted with int()
```

A record with a non-numeric `status` such as `"abc"` would raise inside `int(...)`: that ValueError is **not** caught by the code as written for that line (only the parse step is guarded), which would fail the whole batch. A good first exercise is to handle it and test it. `lambda_handler(event)` simply maps `transform_record` over `event["records"]`.

## Step 3. Index names and spike detection (`firehose/indexing.py`)

`index_name(ts, prefix="logs")` makes a **daily** index name from a Unix timestamp in UTC (`logs-2025-12-17` for 1766000000, `app-1970-01-01` for 0). Daily indices let you delete old data by dropping whole indices and keep each index a manageable size. `error_spike(counts_5xx, window=5, factor=3.0, floor=20)` compares the latest per-minute 5xx count with the **average of the previous 5**, and fires only if it is at least 20 and more than 3x that average. Real results:

```text
[2,3,2,3,2,50]  -> True     50 against an average of 2.4
[2,3,2,3,2,10]  -> False    10 is under the floor of 20
[1,1,1]         -> False    not enough history
[100]*6         -> False    100 is high but not 3x a baseline of 100: a steady high rate is not a "spike"
```

That last case matters: a spike detector tells you about *changes*; also keep an absolute alert for a persistently high error rate.

## Step 4. The OpenSearch monitor (`opensearch/monitor.json`)

A monitor named `http-5xx-spike` that runs **every minute**, searches `logs-*` for documents with `status_class.keyword = 5xx` in the last minute (`size: 0`, it only needs the count), and has a trigger `5xx-over-threshold` (severity 1) with the condition `ctx.results[0].hits.total.value > 500`. So in the deployed monitor the threshold is a flat **500 errors per minute**, while `error_spike` expresses a relative rule; choose one, or run both. Create it through the OpenSearch Alerting API or Dashboards, and add an action (SNS topic or Slack webhook), which the file does not include.

```powershell
# against your domain, with signed requests (awscurl) or a configured master user
awscurl --service es --region us-east-1 -X POST "https://<domain endpoint>/_plugins/_alerting/monitors" -H "Content-Type: application/json" -d "@opensearch/monitor.json"
```

## Step 5. Wire it on AWS (outline, you build it)

1. OpenSearch domain (fine-grained access control, encryption, VPC or restricted policy).
2. Lambda from `firehose/transform.py`, handler `firehose.transform.lambda_handler`.
3. Firehose delivery stream: source Kinesis stream or Direct PUT; processing with the Lambda (set buffer to about 1 MB or 60 s); destination the OpenSearch domain with index `logs` and **rotation `OneDay`** (Firehose appends the date), and an S3 bucket for failed documents.
4. Send test logs: `aws firehose put-record --delivery-stream-name logs --record "Data=eyJwYXRoIjoiL2FwaSIsInN0YXR1cyI6NTAzfQ=="` (base64 for `{"path":"/api","status":503}`).
5. Query in Dashboards: `status_class.keyword:5xx`. Delete the domain and stream afterwards.

## Exercises

1. Guard `int(payload.get("status", 0))` and test a bad status value.
2. Hash or drop `user_email` fields before indexing (privacy).
3. Add `@timestamp` parsing and use it instead of arrival time.
4. Add an index lifecycle policy that deletes `logs-*` after 30 days.
5. Make `error_spike` return the ratio as well as the boolean.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Whole batch fails with `ValueError` | Non-numeric `status` | Guard the conversion |
| Nothing in OpenSearch | Firehose role lacks domain access | Map the role in fine-grained access control |
| Duplicate-looking daily indices | Mixed time zones | Use UTC everywhere (as `index_name` does) |
| Monitor never fires | Mapping lacks `status_class.keyword` | Check the field mapping |
