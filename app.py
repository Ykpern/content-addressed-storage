import hashlib
from pathlib import Path

class Storage:

    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, data):
        h = hashlib.sha256(data).hexdigest()
        p = self.root / h
        if not p.exists():
            p.write_bytes(data)
        return h

    def get(self, h):
        if len(h) != 64 or any((x not in '0123456789abcdef' for x in h)):
            raise ValueError('Invalid identifier')
        data = (self.root / h).read_bytes()
        if hashlib.sha256(data).hexdigest() != h:
            raise ValueError('Corrupt object')
        return data
if __name__ == '__main__':
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as d:
        s = Storage(d)
        h = s.put(b'demo')
        print(h, s.get(h))
