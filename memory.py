"""Persistent memory store."""
import json
from pathlib import Path


class Memory:
    def __init__(self, path=".nova/memory.json"):
        self.path = Path(path)
        self.data = {}

    def load(self):
        if self.path.exists():
            self.data = json.loads(self.path.read_text())

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2))
