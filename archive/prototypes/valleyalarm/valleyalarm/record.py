"""Append-only record of every decision. Each line carries the SHA-256 of the line before it."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

GENESIS = "0" * 64


def _digest(prev, body):
    return hashlib.sha256((prev + json.dumps(body, sort_keys=True)).encode()).hexdigest()


class Recorder:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.rows, self._prev, self._seq = [], GENESIS, 0
        if self.path and self.path.exists():
            self._seq = verify(self.path)
            if self._seq:
                self._prev = json.loads(self.path.read_text(encoding="utf-8").splitlines()[-1])["hash"]
        elif self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, row: dict):
        body = {"seq": self._seq, **json.loads(json.dumps(row))}
        h = _digest(self._prev, body)
        out = {**body, "prev": self._prev, "hash": h}
        self._prev, self._seq = h, self._seq + 1
        self.rows.append(out)
        if self.path:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(out, sort_keys=True) + "\n")
        return out


def verify(path) -> int:
    """Number of lines, or ValueError naming the first line that was changed, removed or reordered."""
    prev, n = GENESIS, 0
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        r = json.loads(line)
        h, p = r.pop("hash"), r.pop("prev")
        if p != prev or _digest(prev, r) != h or r["seq"] != n - 1:
            raise ValueError(f"record broken at line {n}")
        prev = h
    return n
