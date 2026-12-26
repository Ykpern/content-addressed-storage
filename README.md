# Content-Addressed Storage

[![Tests](https://github.com/Ykpern/content-addressed-storage/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/content-addressed-storage/actions/workflows/tests.yml)

When the content is the identity of an object, identical files can reuse storage even if their names differ. This tool demonstrates content addressing and reference-aware cleanup.

## How it works

The object store computes SHA-256 IDs and verifies retrieved content. The report compares logical and physical sizes. The independent object index tracks name-to-digest references, removes a demonstration reference and collects blobs only when no names refer to them.

### Reference-aware object collection

The independent object index hashes bytes, uses logical-name references and collects only unreferenced digests after removing one demonstration reference.

```mermaid
flowchart TD
    START["Initialize object and reference maps"] --> A
    A["Named file contents"] --> B["Hash file contents"]
    B --> C{"Digest already stored?"}
    C -->|Yes| D["Reuse existing object"]
    C -->|No| E["Store new object bytes"]
    D --> F["Map logical name to digest"]
    E --> F
    F --> G{"More input files?"}
    G -->|Yes| A
    G -->|No| H["Remove one demonstration name reference"]
    H --> I["Count remaining references per digest"]
    I --> J{"Object reference count is zero?"}
    J -->|Yes| K["Collect object and add freed bytes"]
    J -->|No| L["Retain referenced object"]
    K --> M["Unique objects, references and freed bytes"]
    L --> M
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/content-addressed-storage.git
cd content-addressed-storage
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`files` maps logical names to text. Multiple names may contain identical strings.

| Field | Shape in the fixture |
| --- | --- |
| `files` | object (3 keys) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "files": {
    "a": "sample",
    "b": "sample",
    "c": "other"
  }
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `bytes_saved` | Core deduplication savings | `6` |
| `engineering_analysis.initial_objects` | Unique object count before reference removal | `2` |
| `engineering_analysis.removed_objects` | Objects collected after removing one reference | `0` |

The `engineering_analysis` section comes from `garbage_collector.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Create two identical entries, then one different entry; observe why removing one duplicate does not necessarily free a blob.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`object_store.py`](object_store.py) | Store and verify hashed objects. |
| [`storage_report.py`](storage_report.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`garbage_collector.py`](garbage_collector.py) | Count references and collect orphans. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `garbage_collector.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_garbage_collector.py`](test_garbage_collector.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['initial_objects'], 2)
self.assertEqual(report['removed_objects'], 0)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_object_store.py
python test_storage_report.py
python test_server.py
python test_garbage_collector.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The model uses sample text and is not a distributed object store, full garbage collector or access-control system.
