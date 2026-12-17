#!/usr/bin/env python3
"""Build a searchable index and source PDFs from the pinned 2027 AGR-6 edition."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import shutil
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile

from pypdf import PdfReader, PdfWriter

SOURCE = "https://publications.mgcafe.uky.edu/sites/publications.ca.uky.edu/files/agr6-2027-weed-control-recommendations-for-kentucky-grain-crops-ada.pdf"
SHA256 = "0a753adf45f435b07e0843f9fea0a58dda44911e6063e0aa1f764671eef016ea"
CHAPTERS = [
    ("Reference", "01-reference", 1, 24),
    ("Corn", "02-corn", 25, 72),
    ("Grain sorghum", "03-grain-sorghum", 73, 77),
    ("Soybean", "04-soybean", 78, 128),
    ("Small grains", "05-small-grains", 129, 140),
    ("Appendix and contacts", "06-appendix", 141, 156),
]
AUTHOR = "Travis Legleiter and Marcelo Zimmer"
NOTICE = "Copyright © 2016 for materials developed by University of Kentucky Cooperative Extension. This publication may be reproduced in portions or its entirety for educational or nonprofit purposes only. Permitted users shall give credit to the author(s) and include this copyright notice."
COMMON_PERENNIAL = ["Field bindweed", "Dandelion", "Hemp dogbane", "Horsenettle", "Common milkweed", "Honeyvine milkweed"]


def extract_text(source, *options):
    result = subprocess.run(["pdftotext", *options, str(source), "-"], check=True, capture_output=True)
    return result.stdout.decode("utf-8").split("\f")[:-1]


def ratings_table(pages, page, name, headers, expected_rows):
    rows = []
    for line in pages[page + 3].splitlines():
        cells = re.split(r" {2,}", line.strip())
        if len(cells) == len(headers) + 1 and all(re.fullmatch(r"[0-9+#*–—-]+", c) for c in cells[1:]):
            if page == 47 and cells[0].startswith("Glufosinate"):
                cells[0] += " (LL-corn)²"
            rows.append(cells)
    if len(rows) != expected_rows:
        raise ValueError(f"Unexpected row count on printed page {page}: {len(rows)}")
    return {"page": page, "title": name, "headers": ["Herbicide", *headers], "rows": rows}


def build_index(source):
    pages = extract_text(source, "-layout")
    if len(pages) != 156:
        raise ValueError("Expected 156 PDF pages")
    contents = [("Conversion factors and water quality notice", 2), ("Pesticide contacts", 156)]
    for text in pages[2:4]:
        for line in text.splitlines():
            match = re.fullmatch(r"\s*(.*?)\s*\.{3,}\s*(\d+)\s*", line)
            if match:
                name, printed = match.groups()
                contents.append((name, int(printed) + 4))
    if len(contents) < 60:
        raise ValueError("Incomplete guide contents")
    page_words = [sorted(set(re.findall(r"[a-z0-9]+", page.lower()))) for page in pages]
    corn = ratings_table(pages, 47, "Corn · Perennial broadleaf weed response",
                           COMMON_PERENNIAL + ["Common pokeweed", "Canada thistle", "Musk thistle", "Trumpetcreeper"], 17)
    soy = ratings_table(pages, 110, "Soybean · Perennial broadleaf weed response",
                          COMMON_PERENNIAL + ["Bigroot morningglory", "Common pokeweed", "Canada thistle", "Trumpetcreeper"], 10)
    corn_post = ratings_table(pages, 46, "Corn · Postemergence weed and crop response", [
        "Barnyardgrass", "Broadleaf signalgrass", "Crabgrass", "Fall panicum", "Foxtail",
        "Seedling johnsongrass", "Rhizome johnsongrass", "Annual ryegrass", "Shattercane", "Yellow nutsedge",
        "Black nightshade", "Burcucumber", "Cocklebur", "Lambsquarters", "Marestail (horseweed)",
        "Morningglory", "Palmer amaranth", "Smooth pigweed", "Prickly sida", "Common ragweed",
        "Giant ragweed", "Sicklepod", "Smartweed", "Velvetleaf", "Waterhemp", "Crop response"
    ], 26)
    for row in corn_post["rows"]:
        if row[3].endswith("5") and len(row[3]) == 2:
            row[3] = row[3][0] + "⁵"
        if row[5] == "96":
            row[5] = "9⁶"
    return {"schema": 1, "pages": page_words, "contents": sorted(contents, key=lambda item: item[1]),
            "chapters": CHAPTERS, "tables": [corn_post, corn, soy]}


def build_sections(source, destination):
    reader = PdfReader(source)
    with ZipFile(destination, "w", ZIP_DEFLATED) as archive:
        archive.writestr("Read-me.txt", f"2027 Weed Control Recommendations for Kentucky Grain Crops (AGR-6)\n"
                        f"Authors: {AUTHOR}\nPublished November 20, 2026.\nSource: {SOURCE}\n\n"
                        f"{NOTICE}\nEach excerpt retains its original tables and footnotes, and includes the publication's copyright page.\n")
        for name, slug, start, end in CHAPTERS:
            writer = PdfWriter()
            for number in range(start, end + 1):
                writer.add_page(reader.pages[number - 1])
            if end != 156:
                writer.add_page(reader.pages[-1])
            writer.add_metadata({"/Title": f"AGR-6 2027 · {name}", "/Author": AUTHOR, "/Subject": NOTICE})
            output = io.BytesIO()
            writer.write(output)
            output.seek(0)
            if len(PdfReader(output).pages) != end - start + 1 + (end != 156):
                raise ValueError(f"Incomplete section: {name}")
            archive.writestr(f"AGR-6-2027-{slug}.pdf", output.getvalue())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("site"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        source = args.input or Path(temp) / "agr6.pdf"
        if not args.input:
            with urlopen(SOURCE, timeout=45) as response, source.open("wb") as target:
                shutil.copyfileobj(response, target)
        if hashlib.sha256(source.read_bytes()).hexdigest() != SHA256:
            raise ValueError("AGR-6 source changed. Verify the edition before rebuilding the guide.")
        index = build_index(source)
        (args.output / "guide-index.json.gz").write_bytes(
            gzip.compress(json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode(), mtime=0))
        build_sections(source, args.output / "AGR-6-2027-Sections.zip")
    print(f"AGR-6: {len(index['pages'])} indexed PDF pages, {len(index['contents'])} contents entries, {len(index['tables'])} data tables.")


if __name__ == "__main__":
    main()
