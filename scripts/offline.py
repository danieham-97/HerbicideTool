#!/usr/bin/env python3
"""Create one offline HTML file with the validated EPA snapshots embedded."""
from base64 import b64encode
from pathlib import Path
import json

site = Path("site")
html = (site / "index.html").read_text(encoding="utf-8")
marker = "<script>\n"
bundle = b64encode((site / "catalog.json.gz").read_bytes()).decode("ascii")
guide = b64encode((site / "guide-index.json.gz").read_bytes()).decode("ascii")
pulas = json.dumps(json.loads((site / "pulas.json").read_text(encoding="utf-8")), ensure_ascii=False)
pulas = pulas.replace("<", "\\u003c")
embedded = (
    '<script type="application/octet-stream" id="offline-catalog">' + bundle + '</script>\n'
    '<script type="application/json" id="offline-pulas">' + pulas + '</script>\n'
    '<script type="application/octet-stream" id="offline-guide">' + guide + '</script>\n'
)
if html.count(marker) != 1:
    raise ValueError("Expected exactly one script insertion point")
(site / "Kentucky-Herbicide-Tool-Offline.html").write_text(html.replace(marker, embedded + marker, 1), encoding="utf-8")
