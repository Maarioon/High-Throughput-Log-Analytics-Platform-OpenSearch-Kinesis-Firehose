# High-Throughput Log Analytics Platform using OpenSearch & Kinesis Firehose

Firehose transformation that parses and enriches log events, routes failures to an S3 backup, and writes to daily OpenSearch indices.

![Architecture](docs/architecture.svg)

## Problem

A security team needs real-time ingestion, indexing and alerting over very high request-rate application logs, while keeping unparseable data for audit.

## Architecture

- Kinesis Data Firehose buffers log records, invokes a transformation Lambda, and delivers to OpenSearch index `logs-yyyy-mm-dd`; failed or unparseable records are delivered unchanged to an S3 backup prefix.
- The transform returns `Ok`, `Dropped` or `ProcessingFailed` per record exactly as Firehose requires, preserving `recordId` order.
- An OpenSearch monitor and CloudWatch alarms alert on HTTP 5xx spikes.

| Component | Role |
|---|---|
| `firehose/transform.py` | Record transformation with per-record result status |
| `firehose/indexing.py` | Daily index naming and 5xx spike detection |
| `opensearch/monitor.json` | 5xx anomaly monitor definition |

## Operational challenges and how this design handles them

| Challenge | Approach |
|---|---|
| One bad record failing a batch | Per-record `ProcessingFailed` routes only that record to S3 backup |
| Index growth | Daily indices allow cheap retention by deleting whole indices |
| Escaping/encoding | Transform decodes base64 and newline-terminates JSON so bulk indexing stays valid |

## Getting started

```bash
pip install -r requirements-dev.txt && python -m pytest
```

## How to prove it works

- `pytest` covers the Firehose response contract, malformed input, health-check records dropped and spike detection.

## Layout

```
src dirs   firehose
other       opensearch
tests/      unit tests
```

## License

MIT
