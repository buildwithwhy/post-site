"""Checks cards.json before the app sees it. Run: python3 tools/check_cards.py [old cards.json] [--supply DAYS]

The app refuses the whole file if one scheduled card is damaged, and moving or
removing a card shifts everyone's calendar, so both are errors here.
"""
import datetime
import json
import os
import sys

SITE = "https://post.hopperlace.tech/"
LAUNCHED = False  # set to True on launch day: from then on, existing days are locked and the supply is watched
TEXT = ["id", "title", "place", "region", "dateDisplay", "era", "creator", "medium", "kind", "collection", "display", "large", "lccn", "sourceUrl",
        "institution", "collectionName", "rightsStatement", "rightsUrl", "creditLine", "context", "contextBasis"]


def problems(feed, old, today):
    items, order, anchor = feed["items"], feed["schedule"]["order"], datetime.date.fromisoformat(feed["schedule"]["anchor"])
    found = []
    ids = [i.get("id") for i in items]
    for name, values in (("item", ids), ("scheduled day", order), ("Library record", [i.get("lccn") for i in items])):
        found += [f"{name} appears twice: {v}" for v in sorted({str(v) for v in values if values.count(v) > 1})]
    found += [f"scheduled card has no item: {i}" for i in order if i not in ids]
    for i in items:
        found += [f"{i.get('id')}: {k} is missing or empty" for k in TEXT if not isinstance(i.get(k), str) or not i[k].strip()]
        if not isinstance(i.get("downloadable"), bool):
            found.append(f"{i.get('id')}: downloadable should be true or false")
        if len(i.get("context") or "") < 40:
            found.append(f"{i.get('id')}: the story is too short")
        if i.get("sourceUrl") != f"https://www.loc.gov/item/{i.get('lccn')}/":
            found.append(f"{i.get('id')}: sourceUrl doesn't match its Library record")
        for k in ("display", "large"):
            url = i.get(k) or ""
            path = url.removeprefix(SITE)
            if not url.startswith(SITE) or not os.path.isfile(path):
                found.append(f"{i.get('id')}: picture is not in this repository: {url}")
            elif open(path, "rb").read(3) != b"\xff\xd8\xff":
                found.append(f"{i.get('id')}: {path} is not a JPEG")
        if i.get("id") in order and not all(os.path.isfile(f"c/{i.get('id')}/{f}") for f in ("index.html", "card.jpg")):
            found.append(f"{i.get('id')}: no page for sending it. Run tools/make_send_pages.py")
    if old:
        was = old["schedule"]
        if LAUNCHED and datetime.date.fromisoformat(was["anchor"]) <= today:  # the calendar has started
            if was["anchor"] != feed["schedule"]["anchor"]:
                found.append("the start date changed after the calendar began")
            if order[:len(was["order"])] != was["order"]:
                found.append("existing days changed: only add new cards to the end")
    return found, len(order) - (today - anchor).days


def main():
    args = sys.argv[1:]
    supply = int(args.pop(args.index("--supply") + 1)) if "--supply" in args else None
    args = [a for a in args if a != "--supply"]
    old = json.load(open(args[0])) if args and os.path.getsize(args[0]) else None
    found, left = problems(json.load(open("cards.json")), old, datetime.datetime.now(datetime.timezone.utc).date())
    print(f"{left} days of cards from today, including today")
    if LAUNCHED and left < 1:
        found.append("the cards have run out, so the app is repeating old ones")
    for f in found:
        print("PROBLEM:", f)
    if found:
        sys.exit(1)
    if LAUNCHED and supply and left < supply:
        sys.exit(2)


if __name__ == "__main__":
    main()
