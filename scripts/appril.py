"""Index exact EPA-listed PPLS label filenames from EPA's public APPRIL workbook."""
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

SOURCE = "https://www3.epa.gov/pesticides/appril/apprildatadump_public.xlsx"
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
TAG = "{" + NS["s"] + "}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
LABEL = re.compile(r"(\d{6})-(\d{5})-(\d{8})\.pdf", re.IGNORECASE)


def xlsx_value(cell, strings):
    value = cell.findtext("s:v", default="", namespaces=NS)
    if cell.get("t") == "s":
        return strings[int(value)]
    if cell.get("t") == "inlineStr":
        return "".join(node.text or "" for node in cell.iter(TAG + "t"))
    return value


def exact_label_files(archive, registrations):
    with ZipFile(archive) as book:
        workbook = ET.fromstring(book.read("xl/workbook.xml"))
        sheet = next(x for x in workbook.findall("s:sheets/s:sheet", NS)
                     if x.get("name") == "ACTIVE_REGISTRATIONS5_PUBLIC_V")
        relationships = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        relative = next(x.get("Target") for x in relationships if x.get("Id") == sheet.get(REL))
        path = relative.lstrip("/") if relative.startswith("/") else "xl/" + relative
        core = ET.fromstring(book.read("docProps/core.xml"))
        revision = core.findtext("{http://purl.org/dc/terms/}created", "")
        if not revision:
            raise ValueError("EPA APPRIL workbook revision is missing")
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            with book.open("xl/sharedStrings.xml") as stream:
                events = ET.iterparse(stream, events=("start", "end"))
                _, root = next(events)
                for event, element in events:
                    if event == "end" and element.tag == TAG + "si":
                        strings.append("".join(x.text or "" for x in element.iter(TAG + "t")))
                        root.remove(element)
        rows = {}
        with book.open(path) as stream:
            parent = None
            columns = {}
            for event, element in ET.iterparse(stream, events=("start", "end")):
                if event == "start" and element.tag == TAG + "sheetData":
                    parent = element
                if event != "end" or element.tag != TAG + "row":
                    continue
                if not columns:
                    columns = {xlsx_value(c, strings): re.sub(r"\d", "", c.get("r", "")) for c in element}
                    if not {"REG_NUM", "LABEL_NAMES"} <= columns.keys():
                        raise ValueError("EPA APPRIL workbook schema changed")
                else:
                    cells = {re.sub(r"\d", "", c.get("r","")): c for c in element}
                    registration_cell = cells.get(columns["REG_NUM"])
                    number = xlsx_value(registration_cell, strings).strip() if registration_cell is not None else ""
                    if number in registrations:
                        label_cell = cells.get(columns["LABEL_NAMES"])
                        labels = xlsx_value(label_cell, strings).split(",") if label_cell is not None else []
                        files = []
                        for label in labels:
                            match = LABEL.fullmatch(label.strip())
                            if match and number == "-".join(str(int(part)) for part in match.group(1, 2)):
                                files.append((match.group(3), match.group(0).lower()))
                        if files:
                            rows[number] = [name for _, name in sorted(set(files), reverse=True)]
                if parent is not None:
                    parent.remove(element)
        if len(rows) < 100:
            raise ValueError("EPA APPRIL join produced too few exact label matches")
        return revision, rows
