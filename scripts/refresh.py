#!/usr/bin/env python3
"""Build a versioned herbicide catalog from EPA PPIS public downloads."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

from appril import SOURCE as APPRIL_SOURCE, exact_label_files

EPA_FILES = "https://www3.epa.gov/pesticides/PPISdata/"
FILES = ("PPIS-XML.zip", "chemname.zip", "formula.zip", "form24c.zip")
SOURCE = "https://www.epa.gov/ingredients-used-pesticide-products/ppis-download-product-information-data"


def text(element, path):
    return (element.findtext(path) or "").strip()


def values(element, path):
    return sorted({node.text.strip() for node in element.findall(path) if node.text and node.text.strip()})


def vocabulary(archive):
    choices = {}
    ranks = {"ISO": 0, "ANSI": 1, "Other Common": 2}
    with ZipFile(archive) as zipped, zipped.open("chemname.txt") as lines:
        for line in lines:
            line = line.decode("latin-1").rstrip("\r\n")
            if len(line) != 297:
                raise ValueError("Unexpected chemical vocabulary layout")
            code, kind, name, preferred = line[:6], line[6:26].strip(), line[26:296].strip(), line[296]
            if not name:
                continue
            choice = (preferred != "Y", ranks.get(kind, 3), name)
            if code not in choices or choice < choices[code]:
                choices[code] = choice
    return {code: choice[-1] for code, choice in choices.items()}


def formulation(archive, member, local, vocabulary_by_code):
    ingredients = defaultdict(set)
    offset = 8 if local else 11
    with ZipFile(archive) as zipped, zipped.open(member) as lines:
        for line in lines:
            row = line.decode("latin-1").rstrip("\r\n")
            if not row or (local and not row.startswith("KY")):
                continue
            if len(row) not in (offset + 6, offset + 13):
                raise ValueError(f"Unexpected {member} record length: {len(row)}")
            registration = row[:offset]
            if not local:
                registration = f"{int(registration[:6])}-{int(registration[6:])}"
            code, raw_percent = row[offset:offset + 6], row[offset + 6:].strip()
            if raw_percent and re.fullmatch(r"\d{7}", raw_percent):
                raw_percent = f"{int(raw_percent) / 10000:.4f}".rstrip("0").rstrip(".")
            ingredients[registration].add((vocabulary_by_code.get(code, ""), code, raw_percent))
    return {reg: sorted(items) for reg, items in ingredients.items()}


def parse_archive(archive, national_ingredients, local_ingredients):
    records = []
    versions = set()
    source_sections = set()
    with ZipFile(archive) as zipped:
        for name in zipped.namelist():
            revision = re.fullmatch(r"PPIS-(SEC3|SEC24C)-(ACTIVE|CANCELLED)-(\d\d-\d\d-\d{4})\.xml", Path(name).name, re.I)
            if not revision:
                continue
            section, status, version = revision.groups()
            source_sections.add((section, status))
            versions.add(datetime.strptime(version, "%m-%d-%Y").date().isoformat())
            local = section == "SEC24C"
            with zipped.open(name) as stream:
                parser = ElementTree.iterparse(stream, events=("start", "end"))
                _, root = next(parser)
                for event, product in parser:
                    if event != "end" or product.tag != "PRODUCT":
                        continue
                    reg = text(product, "EPAREGISTRATIONNUMBER")
                    types = values(product, "TYPESLIST/TYPES/TYPEDESCRIPTION")
                    if any("HERBICIDE" in item.upper() for item in types) and (not local or reg.startswith("KY")):
                        distributors = [
                            [text(row, "PRODUCTNAME"), text(row, "DISTRIBUTORNUMBER"), text(row, "CANCELDATE")]
                            for row in product.findall("DISTRIBUTORLIST/DISTRIBUTOR")
                            if text(row, "PRODUCTNAME") and text(row, "DISTRIBUTORNUMBER")
                        ]
                        records.append({
                            "name": text(product, "PRODUCTNAME"), "reg": reg,
                            "section": "KY 24(c)" if local else "Section 3", "status": status.title(),
                            "approved": text(product, "APPROVEDDATE"), "cancellationOrTransfer": text(product, "CANCELTRANSFERDATE"),
                            "company": text(product, "COMPANY/COMPANYNAME"),
                            "signalWord": text(product, "SIGNALWORD"), "restrictedUseFlag": text(product, "RESTRICTEDUSEPRODUCT"),
                            "formCode": text(product, "PESTICIDEFORM"), "types": types,
                            "ingredients": (local_ingredients if local else national_ingredients).get(reg, []),
                            "brands": values(product, "ALTBRANDNAMELIST/ALTBRANDNAME/ALTBRANDNAME"),
                            "distributors": distributors,
                            "pests": values(product, "PESTLIST/PEST/PESTDESCRIPTION"),
                            "sites": values(product, "SITELIST/SITE/SITEDESCRIPTION"),
                        })
                    root.remove(product)
    expected_sections = {(section, status) for section in ("SEC3", "SEC24C") for status in ("ACTIVE", "CANCELLED")}
    if source_sections != expected_sections or len(versions) != 1 or len(records) < 1000:
        raise ValueError(f"Incomplete or inconsistent EPA snapshot: {source_sections}, {versions}, {len(records)} records")
    return versions.pop(), sorted(records, key=lambda row: (row["name"], row["reg"], row["status"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", type=Path, help="Use downloaded EPA archives from this folder")
    parser.add_argument("--output", type=Path, default=Path("site/catalog.json"))
    args = parser.parse_args()
    with TemporaryDirectory() as temporary:
        directory = args.inputs or Path(temporary)
        if args.inputs is None:
            for filename in FILES:
                with urlopen(EPA_FILES + filename, timeout=90) as response, (directory / filename).open("wb") as target:
                    shutil.copyfileobj(response, target)
        names = vocabulary(directory / "chemname.zip")
        national = formulation(directory / "formula.zip", "formula.txt", False, names)
        local = formulation(directory / "form24c.zip", "form24c.txt", True, names)
        revision, records = parse_archive(directory / "PPIS-XML.zip", national, local)
        workbook = directory / "appril.xlsx"
        if args.inputs is None:
            with urlopen(APPRIL_SOURCE, timeout=100) as response, workbook.open("wb") as target:
                shutil.copyfileobj(response, target)
        appril_revision, labels = exact_label_files(workbook, {row["reg"] for row in records})
        for row in records:
            row["labelFiles"] = labels.get(row["reg"], [])
    content = {
        "schema": 1, "published": revision, "retrieved": datetime.now(timezone.utc).isoformat(),
        "source": SOURCE, "apprilPublished": appril_revision, "apprilSource": APPRIL_SOURCE, "records": records,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pending = args.output.with_suffix(".tmp")
    pending.write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    pending.replace(args.output)
    print(f"EPA PPIS {revision}: {len(records):,} herbicide registrations. APPRIL: {len(labels):,} exact-registration label lists.")


if __name__ == "__main__":
    main()
