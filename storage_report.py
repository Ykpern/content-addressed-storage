"""Build an object manifest, deduplicate repeated file content, verify every object digest, and report storage savings and reference counts."""
from object_store import Storage
from tempfile import TemporaryDirectory
from collections import Counter
from pathlib import Path

def base_run(data):
    with TemporaryDirectory() as d:
        s = Storage(d)
        manifest = {}
        references = Counter()
        logical = 0
        for name, text in data['files'].items():
            raw = text.encode()
            digest = s.put(raw)
            manifest[name] = digest
            references[digest] += 1
            logical += len(raw)
        actual = sum((p.stat().st_size for p in Path(d).iterdir()))
        verified = all((s.get(h) == data['files'][n].encode() for n, h in manifest.items()))
        return {'manifest': manifest, 'references': dict(references), 'logical_bytes': logical, 'physical_bytes': actual, 'bytes_saved': logical - actual, 'verified': verified}


from garbage_collector import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
