"""Deterministic external adapters. Never contact live services."""
from copy import deepcopy

class Clock:
    def __init__(self): self.value = 1800000000.0
    def __call__(self): return self.value
    def advance(self, seconds): self.value += seconds

class Faults:
    def __init__(self): self.at = None
    def hit(self, boundary):
        if self.at == boundary: raise RuntimeError('injected ' + boundary)


class GitHub(Faults):
    def __init__(self, payload): super().__init__(); self.payload=deepcopy(payload); self.valid=True; self.reads=0
    def verify(self, payload, building=True, marker_id=None):
        self.reads+=1; self.hit('before_source_read')
        if not self.valid or payload != self.payload: raise RuntimeError('current issue/source changed')
        self.hit('after_source_read'); return True
