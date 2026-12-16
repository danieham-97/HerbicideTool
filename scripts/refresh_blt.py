#!/usr/bin/env python3
"""Publish Kentucky PULA research records from EPA's public API."""
import argparse
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

EPA_API = "https://blt.epa.gov/blt/api/pulas_public"
OFFICIAL_MAP = "https://www.epa.gov/endangered-species/bulletins-live-two-view-bulletins"


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in {"p", "br", "li", "div"}:
            self.parts.append(" ")


def plain_text(value):
    parser = PlainText()
    parser.feed(value or "")
    parser.close()
    return " ".join("".join(parser.parts).split())


def build_snapshot(payload):
    if not isinstance(payload, list):
        raise ValueError("Unexpected EPA BLT data format")
    records = []
    for area in payload:
        if not all(key in area for key in ("states", "limitations", "pula_id")):
            raise ValueError("EPA BLT response lacks required fields")
        kentucky = [state for state in area["states"] if state.get("state_abbr") == "KY"]
        if not kentucky:
            raise ValueError("State filter did not return Kentucky PULAs")
        counties = sorted({county["name"] for state in kentucky for county in state.get("counties", [])})
        records.append({
            "id": area["pula_id"], "name": area.get("event_name"), "effective": area.get("effective_date"),
            "counties": counties, "limitations": [{
                "id": limit.get("limitation_id"), "code": limit.get("code"),
                "reg": limit.get("product_registration_number"), "product": limit.get("product_name"),
                "updated": limit.get("last_update"), "text": plain_text(limit.get("limitation")),
            } for limit in area["limitations"] if not limit.get("in_review")],
        })
    return {"schema": 1, "retrieved": datetime.now(timezone.utc).isoformat(), "source": OFFICIAL_MAP, "records": records}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("site/pulas.json"))
    args = parser.parse_args()
    if args.input:
        payload = json.loads(args.input.read_text())
    else:
        query = urlencode({
            "where": json.dumps({"states": {"state_abbr": "KY"}}),
            "select": json.dumps({"pula_id": 1, "event_name": 1, "effective_date": 1, "limitations": 1, "states": 1}),
        })
        with urlopen(EPA_API + "?" + query, timeout=35) as response:
            payload = json.load(response)
    snapshot = build_snapshot(payload)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pending = args.output.with_suffix(".tmp")
    pending.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
    pending.replace(args.output)
    print(f"EPA BLT: {len(snapshot['records'])} public Kentucky PULA research records.")


if __name__ == "__main__":
    main()
