"""Fetches the large pictures for the chosen cards, for cropping."""
import json
import os

from loc import get
from stories import STORIES

records = {r["lccn"]: r for n in ("photochrom", "wpa") for r in json.load(open(f"collector/catalogue/{n}.json"))["records"]}
extra = json.load(open("collector/pictures/result.json"))["niagara"]
records[extra["lccn"]] = extra
os.makedirs("collector/large", exist_ok=True)
for lccn in STORIES:
    path = f"collector/large/{lccn}.jpg"
    if not os.path.exists(path):
        body, _ = get(records[lccn]["large"], pause=0.7)
        open(path, "wb").write(body)
