"""Saves both collections' catalogue records to collector/catalogue/."""
import json
import os
import sys

from loc import Refused, compact, get_json

COLLECTIONS = {"photochrom": "photochrom-prints", "wpa": "works-progress-administration-posters"}
os.makedirs("collector/catalogue", exist_ok=True)
for name, slug in COLLECTIONS.items():
    records, page, note = {}, 1, "complete"
    while True:
        try:
            data = get_json(f"https://www.loc.gov/collections/{slug}/?fo=json&c=150&sp={page}&at=results,pagination")
        except Refused as error:
            note = f"stopped: {error}"
            break
        except Exception as error:
            note = f"failed on page {page}: {error!r}"
            break
        for result in data.get("results") or []:
            record = compact(result)
            if record.get("lccn"):
                records[record["lccn"]] = record
        if not (data.get("pagination") or {}).get("next"):
            break
        page += 1
    print(name, len(records), note)
    with open(f"collector/catalogue/{name}.json", "w") as f:
        json.dump({"note": note, "pages": page, "records": list(records.values())}, f, ensure_ascii=False, separators=(",", ":"))
    if note.startswith("stopped"):
        sys.exit(0)
