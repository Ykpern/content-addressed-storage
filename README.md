# Content-Addressed Storage

When the content is the identity of an object, identical files can reuse storage even if their names differ. This tool demonstrates content addressing and reference-aware cleanup.

[![Tests](https://github.com/Ykpern/content-addressed-storage/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/content-addressed-storage/actions/workflows/tests.yml)

## Reference counting is not content hashing

The object store computes SHA-256 IDs and verifies retrieved content. The report compares logical and physical sizes. The independent object index tracks name-to-digest references, removes a demonstration reference and collects blobs only when no names refer to them.

Digest verification checks bytes on retrieval; reference accounting decides whether deleting a blob is safe. Measure physical payload storage separately from metadata and garbage-collection bookkeeping.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`object_store.py`](object_store.py) | Store and verify hashed objects | `Storage` |
| [`storage_report.py`](storage_report.py) | Deduplication and cleanup report (scenario orchestration) | `base_run`, `run` |
| [`garbage_collector.py`](garbage_collector.py) | Count references and collect orphans | `ObjectIndex`, `analyze` |

## Three names but only two payloads

Files `a` and `b` share the text `sample`, while `c` has another value. Six logical bytes are saved by content reuse. Removing one reference in the analysis does not collect a still-referenced blob.

`files` maps logical names to text. Multiple names may contain identical strings.

Input from [`examples/scenario.json`](examples/scenario.json):

```json
{
  "files": {
    "a": "sample",
    "b": "sample",
    "c": "other"
  }
}
```

| Measurement | Result | Report field |
| --- | --- | --- |
| Core deduplication savings | `6` | `bytes_saved` |
| Unique object count before reference removal | `2` | `engineering_analysis.initial_objects` |
| Objects collected after removing one reference | `0` | `engineering_analysis.removed_objects` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/content-addressed-storage.git
cd content-addressed-storage
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Create two identical entries, then one different entry; observe why removing one duplicate does not necessarily free a blob.

## Model assumptions and limits

The model uses sample text and is not a distributed object store, full garbage collector or access-control system.

## Algorithm verification

[`test_garbage_collector.py`](test_garbage_collector.py) checks the sample invariants, including:

```python
self.assertEqual(report['initial_objects'], 2)
self.assertEqual(report['removed_objects'], 0)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_object_store.py
python test_storage_report.py
python test_server.py
python test_garbage_collector.py
python test_client.py
python test_batch_runner.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
