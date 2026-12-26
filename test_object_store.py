from object_store import Storage
from tempfile import TemporaryDirectory
from pathlib import Path
with TemporaryDirectory() as d:
    s = Storage(d)
    h = s.put(b'abc')
    assert s.put(b'abc') == h and s.get(h) == b'abc'
    (Path(d) / h).write_bytes(b'bad')
    try:
        s.get(h)
    except ValueError:
        pass
    else:
        raise AssertionError('Corruption accepted')
print('Storage tests passed')
