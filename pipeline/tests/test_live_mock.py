"""Exercise the live-download path (link discovery, zip extraction, xlsx header
detection) against a local mock server. This validates our logic, NOT EPA's real
file formats - those need a run with network access to epa.gov / hracglobal.com."""
import io
import shutil
import sys
import threading
import urllib.request
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_data as bd  # noqa: E402


def make_zip(names):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in names:
            z.write(bd.FIXTURES / n, f"data/{n}")  # nested folder, like real archives may be
    return buf.getvalue()


def make_xlsx():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["2026 HRAC Global Herbicide MoA Classification"])  # title row above the header
    ws.append([])
    ws.append(["Active ingredient", "HRAC Global MoA", "Legacy WSSA group", "Mode of action"])
    import csv
    for r in list(csv.reader(open(bd.FIXTURES / "hrac_master.csv")))[1:]:
        ws.append(r)
    b = io.BytesIO(); wb.save(b); return b.getvalue()


@pytest.fixture
def server(monkeypatch):
    files = {
        "/ppis": b'<a href="/f/Section3-active.zip">s3</a> <a href="/f/other.pdf">x</a> <a href="/f/Vocabulary.zip">v</a>',
        "/f/Section3-active.zip": make_zip(["PRODUCT.TXT", "FORMULA.TXT", "PRODTYPE.TXT", "PRODSITE.TXT", "PRODPEST.TXT"]),
        "/f/Vocabulary.zip": make_zip(["TYPENAME.TXT", "CHEMNAME.TXT", "CHEMCAS.TXT", "COMPANY.TXT", "FORMNAME.TXT",
                                       "TOXNAME.TXT", "SITENAME.TXT", "PESTNAME.TXT"]),
        "/hrac": b'<a href="/f/2026-Herbicide-MoA-Classification-Master-List-with-Molecular-Structures.xlsx">a</a>'
                 b'<a href="/f/2026-Herbicide-MoA-Classification-Master-List-without-Molecular-Structures.xlsx">b</a>',
        "/f/2026-Herbicide-MoA-Classification-Master-List-without-Molecular-Structures.xlsx": make_xlsx(),
    }

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = files.get(self.path)
            self.send_response(200 if body else 404); self.end_headers()
            body and self.wfile.write(body)
        def log_message(self, *a): pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    monkeypatch.setitem(bd.SCOPE, "ppis_page", base + "/ppis")
    monkeypatch.setitem(bd.SCOPE, "hrac_page", base + "/hrac")
    monkeypatch.setitem(bd.SCOPE, "allow_small", True)
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))  # bypass proxy for localhost
    yield base
    srv.shutdown()


def test_live_path_end_to_end(server, tmp_path):
    folder, hrac, srcs = bd.fetch_live(tmp_path)
    data = bd.build(folder, hrac, False, srcs)
    assert data["meta"]["sample"] is False
    assert len(data["products"]) == 6
    triple = next(p for p in data["products"] if "Triple" in p["name"])
    assert triple["moa"] == ["5", "15", "27"]
    assert "without-Molecular" in srcs[1]["url"]  # prefers the lighter list


def test_no_zip_links_fails_clearly(server, monkeypatch, tmp_path):
    monkeypatch.setitem(bd.SCOPE, "ppis_page", server + "/hrac")  # page with no zips
    with pytest.raises(bd.ScopeError, match="No .zip links"):
        bd.fetch_live(tmp_path)
