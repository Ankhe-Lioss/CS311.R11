"""Tải văn bản gốc của UIT về data/raw theo data/sources.json."""
import json
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
(DATA / "raw").mkdir(exist_ok=True)
for d in json.loads((DATA / "sources.json").read_text(encoding="utf-8"))["documents"]:
    out = DATA / "raw" / d["file"]
    if not out.exists():
        req = urllib.request.Request(d["url"], headers={"User-Agent": "Mozilla/5.0"})
        out.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    print(out.name, out.stat().st_size)
