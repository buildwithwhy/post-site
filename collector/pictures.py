"""Fetches the shortlisted pictures for review, and records whether the large version loads."""
import json
import os

from loc import Refused, compact, get, get_json

records = {}
for name in ("photochrom", "wpa"):
    for record in json.load(open(f"collector/catalogue/{name}.json"))["records"]:
        records[record["lccn"]] = record
os.makedirs("collector/pictures", exist_ok=True)
result = {}
try:
    data = get_json("https://www.loc.gov/item/2016802642/?fo=json&at=item")
    result["niagara"] = compact(data["item"])
except Exception as error:
    result["niagara"] = repr(error)
for lccn in open("collector/shortlist.txt").read().split():
    record = records[lccn]
    try:
        small, _ = get(record["display"], pause=0.7)
        large, kind = get(record["large"], pause=0.7)
        open(f"collector/pictures/{lccn}.jpg", "wb").write(small)
        result[lccn] = {"large": len(large), "type": kind}
    except Refused as error:
        result["stopped"] = str(error)
        break
    except Exception as error:
        result[lccn] = repr(error)
json.dump(result, open("collector/pictures/result.json", "w"), indent=1, ensure_ascii=False)
