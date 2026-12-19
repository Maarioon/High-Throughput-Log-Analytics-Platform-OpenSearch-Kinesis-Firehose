# High-Throughput Log Analytics Platform using OpenSearch & Kinesis Firehose: step-by-step guide

> Follow this document from top to bottom and you will have the whole project running on your own machine, understand every moving part, and know exactly what to change to build your own version. Commands are given for **Windows PowerShell** and for **macOS / Linux (bash)** wherever they differ.

## Contents

1. [What you are building](#what-you-are-building)
2. [Prerequisites](#prerequisites)
3. [Get the code](#get-the-code)
4. [Project map: what every file is for](#project-map-what-every-file-is-for)
5. [Set up your local environment](#set-up-your-local-environment)
6. [Build and understand it, step by step](#build-and-understand-it-step-by-step)
7. [Verify it works](#verify-it-works)
8. [How the CI pipeline protects you](#how-the-ci-pipeline-protects-you)
9. [Make it your own](#make-it-your-own)
10. [Troubleshooting](#troubleshooting)
11. [Clean up](#clean-up)
12. [Further reading](#further-reading)

## What you are building

Firehose transformation that parses and enriches log events, routes failures to an S3 backup, and writes to daily OpenSearch indices.

**The problem it solves.** A security team needs real-time ingestion, indexing and alerting over very high request-rate application logs, while keeping unparseable data for audit.

![Architecture](architecture.svg)

*Figure 1: the architecture you will assemble. The same diagram, with a written walkthrough of every box and arrow, is in [architecture.md](architecture.md).*

| | |
|---|---|
| Difficulty | Beginner-friendly |
| Time to reproduce | 1 to 2 hours |
| What you need | Git, Python 3.11+ |
| Cloud cost | Nothing. Everything runs locally. |

**How much has been verified.** The unit tests pass (3 tests on the last run). Anything not listed here is a design described in the documentation rather than something measured.

## Prerequisites

Install each tool below, then run its check command. Every check should print a version number rather than an error.

| Tool | Windows (PowerShell) | macOS (Homebrew) | Check |
|---|---|---|---|
| Git | `winget install --id Git.Git -e` | `brew install git` | `git --version` |
| Python 3.12+ | `winget install --id Python.Python.3.12 -e` | `brew install python@3.12` | `python --version` |

On Linux use your package manager (`apt`, `dnf`, ...) or the vendor's download page for the same tools.

## Get the code

```bash
git clone https://github.com/Maarioon/High-Throughput-Log-Analytics-Platform-OpenSearch-Kinesis-Firehose.git
cd High-Throughput-Log-Analytics-Platform-OpenSearch-Kinesis-Firehose
```
Look around before you run anything:

```bash
ls            # macOS / Linux
dir           # Windows
```
## Project map: what every file is for

| Path | What it is |
|---|---|
| `.editorconfig` | Editor formatting rules |
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `.gitignore` | Files Git must never track (virtualenvs, state, secrets) |
| `LICENSE` | MIT license |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `docs/architecture.svg` | Architecture diagram (vector) |
| `firehose/__init__.py` | Package marker |
| `firehose/indexing.py` | Index naming and error-spike detection. |
| `firehose/transform.py` | Kinesis Firehose transformation: returns one result per input record. |
| `opensearch/monitor.json` | JSON data or policy document |
| `requirements-dev.txt` | Python dependencies |
| `tests/__init__.py` | Package marker |
| `tests/test_core.py` | Unit tests (3 test functions) |

## Set up your local environment

**Step 1. Create an isolated Python environment** so this project's packages do not mix with anything else on your machine.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell refuses to run the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```
Your prompt now starts with `(.venv)`. Everything you install from here stays inside this folder.

**Step 2. Install the dependencies.**

```bash
pip install -r requirements-dev.txt
```
`requirements-dev.txt` lists exactly what is needed:

```text
pytest>=8
```
**Step 3. Run the tests.** This is the quickest way to prove your environment is correct.

```bash
python -m pytest -v
```
What you should see: every test line ending in `PASSED`, and a final summary like:

```text
3 passed, 1 warning in 0.04s
```
## Build and understand it, step by step

This is the heart of the guide. Each step explains **what** you are building, **why** it is designed that way, and shows the real code from this repository so you can copy the approach for your own project.

### Step 1. Kinesis Data Firehose buffers log records, invokes a transformation Lambda, and...

**What and why.** Kinesis Data Firehose buffers log records, invokes a transformation Lambda, and delivers to OpenSearch index `logs-yyyy-mm-dd`; failed or unparseable records are delivered unchanged to an S3 backup prefix.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 2. The transform returns Ok, Dropped or ProcessingFailed per record exactly as Firehose...

**What and why.** The transform returns `Ok`, `Dropped` or `ProcessingFailed` per record exactly as Firehose requires, preserving `recordId` order.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 3. An OpenSearch monitor and CloudWatch alarms alert on HTTP 5xx spikes.

**What and why.** An OpenSearch monitor and CloudWatch alarms alert on HTTP 5xx spikes.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 4. Supporting files that wire the pieces together

**What and why.** Supporting files that wire the pieces together

**Files for this step:** `firehose/indexing.py`, `firehose/transform.py`

`firehose/indexing.py` explained: Index naming and error-spike detection.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `index_name` | def | `(ts: int, prefix: str='logs') -> str` | see source |
| `error_spike` | def | `(counts_5xx: list[int], window: int=5, factor: float=3.0, floor: int=20) -> bool` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `index_name` (line 7)
  - **Takes** `ts` (`int`), `prefix` (`str`)
  - **Calls** `fromtimestamp`
  - **Returns** `f'{prefix}-{dt.datetime.fromtimestamp(ts, dt.timezone.utc):%Y-%m-%d}'`
- `error_spike` (line 11)
  - **Takes** `counts_5xx` (`list[int]`), `window` (`int`), `factor` (`float`), `floor` (`int`)
  - **Decides on** `len(counts_5xx) <= window`
  - **Returns** `counts_5xx[-1] >= floor and counts_5xx[-1] > base * factor`; `False`

<details>
<summary><code>firehose/indexing.py</code> (15 lines) &mdash; click to read the full file</summary>

```python
"""Index naming and error-spike detection."""
from __future__ import annotations

import datetime as dt


def index_name(ts: int, prefix: str = "logs") -> str:
    return f"{prefix}-{dt.datetime.fromtimestamp(ts, dt.timezone.utc):%Y-%m-%d}"


def error_spike(counts_5xx: list[int], window: int = 5, factor: float = 3.0, floor: int = 20) -> bool:
    if len(counts_5xx) <= window:
        return False
    base = sum(counts_5xx[-window - 1:-1]) / window
    return counts_5xx[-1] >= floor and counts_5xx[-1] > base * factor
```

</details>

`firehose/transform.py` explained: Kinesis Firehose transformation: returns one result per input record.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `transform_record` | def | `(rec: dict) -> dict` | Raises: `ValueError('payload must be a JSON object')` |
| `lambda_handler` | def | `(event, context=None)` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `transform_record` (line 8)
  - **Takes** `rec` (`dict`)
  - **Decides on** `payload.get('path') == '/healthz'`; `not isinstance(payload, dict)`
  - **Calls** `decode`, `loads`, `ValueError`, `b64encode`, `encode`, `b64decode`, `dumps`
  - **Returns** `{'recordId': rid, 'result': 'Ok', 'data': data}`; `{'recordId': rid, 'result': 'Dropped', 'data': rec['data']}`; `{'recordId': rid, 'result': 'ProcessingFailed', 'data': rec['data']}`
  - **Raises** `ValueError('payload must be a JSON object')`
- `lambda_handler` (line 24)
  - **Takes** `event`, `context`
  - **Calls** `transform_record`
  - **Returns** `{'records': [transform_record(r) for r in event['records']]}`

<details>
<summary><code>firehose/transform.py</code> (25 lines) &mdash; click to read the full file</summary>

```python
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
```

</details>

**Checkpoint 4.** Run `python -m pytest -v` again; the tests that exercise these files must still pass. If a test fails, the failure message names the exact function and the expected value.

## Verify it works

The tests are the executable specification of the behaviour. Run them all, then one file or one test while you work:

```bash
python -m pytest -v
python -m pytest tests/ -k <word-in-test-name> -v
```
| Test file | Test | What it proves |
|---|---|---|
| `tests/test_core.py` | `test_contract_preserves_ids_and_statuses` | Contract preserves ids and statuses. |
| `tests/test_core.py` | `test_non_object_json_fails` | Non object json fails. |
| `tests/test_core.py` | `test_index_name_and_spike` | Index name and spike. |

To see that a test genuinely protects behaviour, break the code on purpose (for example change a threshold constant), run the tests, watch the matching test fail with a clear message, then undo the change.

**Further checks suggested by the project:**

- `pytest` covers the Firehose response contract, malformed input, health-check records dropped and spike detection.

## How the CI pipeline protects you

`.github/workflows/ci.yml` runs automatically on every push and pull request on GitHub, so nobody can merge code that breaks the checks. Its steps, in order:


Open the **Actions** tab of your fork to watch it run. A red cross means a step failed; click it to read the log, fix the cause locally with the same command, and push again.

<details>
<summary><code>.github/workflows/ci.yml</code> (18 lines) &mdash; click to read the full file</summary>

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements-dev.txt
      - run: python -m pytest -q
```

</details>

## Make it your own

Follow this checklist to turn the project into your own, not a copy of mine:

1. **Fork or copy.** Click *Fork* on GitHub (or `git clone` then delete `.git` and run `git init`) so history starts clean.
2. **Rename identifiers.** Search for the project's resource and package names and replace them with yours: `git grep -n "<old-name>"`.
3. **Swap the inputs.** Replace sample data and config values with your own sources, keeping the data shapes the tests expect.
4. **Change one behaviour at a time.** Write or edit a test first, watch it fail, change the code until it passes.
5. **Keep the tests green.** They are your safety net when you change thresholds, schemas or rules.
6. **Update the diagram** in `docs/architecture.svg` and the notes in `docs/architecture.md` whenever the design changes, so the documentation stays true.
7. **Never commit secrets or account IDs.** Use environment variables or a secret manager; `.gitignore` already excludes common secret files.

### Design decisions you should understand before changing anything

| Challenge | Approach |
|---|---|
| One bad record failing a batch | Per-record `ProcessingFailed` routes only that record to S3 backup |
| Index growth | Daily indices allow cheap retention by deleting whole indices |
| Escaping/encoding | Transform decodes base64 and newline-terminates JSON so bulk indexing stays valid |

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `python` is not recognized | Python not on PATH | Reinstall and tick *Add python.exe to PATH*; or use `py` on Windows |
| `ModuleNotFoundError` when running tests | Virtual environment not active or dependencies not installed | Activate `.venv`, then re-run the install command |
| PowerShell: *running scripts is disabled* | Execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pytest` collects 0 tests | Wrong directory | Run it from the repository root, where `conftest.py` lives |

## Clean up

Leave the Python environment with `deactivate` and delete the `.venv` folder when you no longer need it.

## Further reading

- [pytest documentation](https://docs.pytest.org/)
- [OpenSearch documentation](https://opensearch.org/docs/latest/)
- [GitHub Actions documentation](https://docs.github.com/actions)

- Architecture write-up for this repo: [architecture.md](architecture.md)

