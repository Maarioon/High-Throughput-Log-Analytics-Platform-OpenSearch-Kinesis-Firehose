# High-Throughput Log Analytics Platform using OpenSearch & Kinesis Firehose

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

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

Full detail, with Windows and macOS/Linux commands, expected output and troubleshooting, is in the [step-by-step guide](docs/STEP-BY-STEP.md). The short version:

1. Install Git and Python 3.11+ (add Docker Desktop and Terraform if the guide's prerequisites list them).
2. Clone and enter the repo: `git clone https://github.com/Maarioon/High-Throughput-Log-Analytics-Platform-OpenSearch-Kinesis-Firehose.git` then `cd` into it.
3. Create and activate a virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (macOS/Linux).
4. Install and test:

```bash
pip install -r requirements-dev.txt && python -m pytest
```

5. Continue with *Build and understand it, step by step* in the guide to run the stack, deploy and adapt it.

## How to prove it works

- `pytest` covers the Firehose response contract, malformed input, health-check records dropped and spike detection.

## Layout

Every tracked file and what it is for (the step-by-step guide explains each one in depth):

| Path | What it is |
|---|---|
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `firehose/indexing.py` | Index naming and error-spike detection. |
| `firehose/transform.py` | Kinesis Firehose transformation: returns one result per input record. |
| `opensearch/monitor.json` | JSON data or policy document |
| `requirements-dev.txt` | Python dependencies |
| `tests/test_core.py` | Unit tests (3 test functions) |

## License

MIT
