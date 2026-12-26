"""Reference-counted content inventory and unreachable object collection."""

import hashlib
from collections import Counter

class ObjectIndex:
    def __init__(self): self.objects={}; self.refs={}
    def put(self,name,value):
        raw=value.encode()
        digest=hashlib.sha256(raw).hexdigest()
        self.objects[digest]=raw
        self.refs[name]=digest
    def delete(self,name): self.refs.pop(name,None)
    def collect(self):
        references=Counter(self.refs.values())
        orphaned=[key for key in self.objects if references[key]==0]
        freed=sum(len(self.objects.pop(key)) for key in orphaned)
        return len(orphaned),freed

def analyze(data):
    index=ObjectIndex()
    for name,value in data["files"].items(): index.put(name,value)
    unique=len(index.objects)
    if index.refs: index.delete(sorted(index.refs)[0])
    removed,freed=index.collect()
    return {"initial_objects":unique,"remaining_objects":len(index.objects),"freed_bytes":freed,
            "removed_objects":removed,"references":dict(Counter(index.refs.values()))}
