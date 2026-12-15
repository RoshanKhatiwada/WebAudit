import json
import os
from pathlib import Path
from threading import Lock

class LocalHistory:
    def __init__(self, directory):
        self.path = Path(directory) / "history.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = Lock()

    def list(self):
        with self.lock:
            return self._read()

    def _read(self):
        return json.loads(self.path.read_text()) if self.path.exists() else []

    def save(self, report):
        with self.lock:
            items = [report, *self._read()][:30]
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(items, indent=4))
            temporary.replace(self.path)

class MongoHistory:
    def __init__(self, url):
        from pymongo import MongoClient, DESCENDING
        client = MongoClient(url, serverSelectionTimeoutMS=4000)
        self.collection = client.webaudit.reports
        self.collection.create_index([("createdAt", DESCENDING)])

    def list(self):
        return list(self.collection.find({}, {"_id": 0}).sort("createdAt", -1).limit(30))

    def save(self, report):
        self.collection.insert_one(dict(report))

def history_store():
    url = os.getenv("MONGO_URL")
    return MongoHistory(url) if url else LocalHistory(os.getenv("DATA_DIR", "data"))
