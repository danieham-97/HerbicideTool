"""Verify that the served and offline builds contain the same EPA snapshots."""
import base64
import gzip
from html.parser import HTMLParser
import json
from pathlib import Path
from zipfile import ZipFile
import subprocess

SITE = Path("site")


class AppScripts(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.scripts = {}
        self.current = None
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.current = dict(attrs).get("id", "app")
            if self.current in self.scripts:
                raise ValueError(f"Duplicate script: {self.current}")
            self.scripts[self.current] = ""

    def handle_endtag(self, tag):
        if tag == "script":
            self.current = None

    def handle_data(self, data):
        if self.current is not None:
            self.scripts[self.current] += data


def main():
    compressed = (SITE / "catalog.json.gz").read_bytes()
    catalog = json.loads(gzip.decompress(compressed))
    pulas = json.loads((SITE / "pulas.json").read_bytes())
    website = AppScripts((SITE / "index.html").read_text(encoding="utf-8"))
    offline = AppScripts((SITE / "Kentucky-Herbicide-Tool-Offline.html").read_text(encoding="utf-8"))
    if catalog["schema"] != 1 or len(catalog["records"]) < 1000 or pulas["schema"] != 1:
        raise ValueError("EPA snapshot validation failed")
    label_count = sum(bool(record["labelFiles"]) for record in catalog["records"])
    if label_count < 100:
        raise ValueError("APPRIL label links are missing")
    if base64.b64decode(offline.scripts["offline-catalog"], validate=True) != compressed:
        raise ValueError("Offline catalog differs from the served EPA snapshot")
    if json.loads(offline.scripts["offline-pulas"]) != pulas:
        raise ValueError("Offline PULA data differs from the served EPA snapshot")
    guide = (SITE / "guide-index.json.gz").read_bytes()
    guide_data = json.loads(gzip.decompress(guide))
    if len(guide_data["pages"]) != 156 or len(guide_data["tables"]) != 3:
        raise ValueError("AGR-6 guide index is incomplete")
    if base64.b64decode(offline.scripts["offline-guide"], validate=True) != guide:
        raise ValueError("Offline guide index differs from the served index")
    with ZipFile(SITE / "AGR-6-2027-Sections.zip") as sections:
        if len(sections.namelist()) != 7 or sections.testzip() is not None:
            raise ValueError("AGR-6 chapter downloads are incomplete")
    if offline.scripts["app"] != website.scripts["app"]:
        raise ValueError("Offline and website scripts differ")
    subprocess.run(["node", "--check", "-"], input=website.scripts["app"], text=True, check=True)
    print(f"Verified {len(catalog['records']):,} EPA registrations, {label_count:,} label lists and {len(pulas['records'])} PULA research records.")


if __name__ == "__main__":
    main()
