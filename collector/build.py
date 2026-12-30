"""Builds cards.json and the trimmed pictures from stories.py and the saved records.

python3 collector/build.py <output folder> [--data-only]
"""
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stories import SAVED_FOR, STORIES  # noqa: E402

SITE = "https://post.hopperlace.tech"
ANCHOR = "2027-01-01"  # the first card's day; reset once, at launch
FIRST = ["a-year-of-good-reading"]
PINNED = {"in-march-read": "03-01"}
WINTER = {"st-moritz-winter", "davos-chalet", "olympic-bobsled-run"}


def records():
    found = {r["lccn"]: dict(r, poster=n == "wpa") for n in ("photochrom", "wpa") for r in json.load(open(f"{HERE}/catalogue/{n}.json"))["records"]}
    extra = json.load(open(f"{HERE}/pictures/result.json"))["niagara"]
    found[extra["lccn"]] = dict(extra, poster=False)
    return found


def when(text):
    text = text.split("\n")[0].strip(" .[]")
    if text == "189?":
        return "1890s"
    if text == "ca. between February and March 1939":
        return "c. early 1939"
    m = re.fullmatch(r"between (ca\. )?(\d{4}) and (?:ca\. )?(\d{4})", text) or re.fullmatch(r"(ca\. )(\d{4})-(\d{4})", text)
    if m:
        return f"{'c. ' if m[1] else ''}{m[2]}–{m[3]}"
    m = re.fullmatch(r"(ca\. |c)?(\d{4})( or \d{4})?", text)
    assert m, text
    return f"{'c. ' if m[1] == 'ca. ' else ''}{m[2]}{m[3] or ''}"


def who(record, poster):
    people = []
    for c in record.get("creators", []):
        m = re.fullmatch(r"(.+?)(?:, \d{4}-(?:\d{4})?)? ?(?:\((artist|designer|photographer|publisher|sponsor)\))?", c.strip())
        name, role = m[1], m[2]
        if role == "sponsor":
            continue
        name = {"Powell, C. Don (Chester)": "Chester Don Powell"}.get(name, name)
        if role in ("artist", "designer", "photographer") and ", " in name:
            last, first = name.split(", ", 1)
            name = f"{first} {last}"
        people.append(f"{name} ({role})" if role else name)
    notes = " ".join(record.get("notes", []))
    if "Designed by Carken" in notes:
        people.append("Carken (designer)")
    if "designed by J. Hirt" in notes:
        people.append("J. Hirt (designer)")
    if "possibly designed by" in notes:
        people.append("Possibly Chester Don Powell (designer)")
    if "Orell Fussli" in (record.get("created") or ""):
        people.append("Orell Füssli & Co. (publisher)")
    return "; ".join(people) or ("Artist not recorded" if poster else "Photographer not recorded")


def item(lccn, record):
    ident, title, place, region, theme, essay, story = STORIES[lccn]
    poster = record["poster"]
    if poster:
        holding = "Work Projects Administration Poster Collection"
    elif "Detroit Publishing" in (record.get("partOf") or ""):
        holding = "Detroit Publishing Company Photograph Collection"
    else:
        holding = "Photochrom Print Collection"
    basis = "From the Library of Congress record for this " + ("poster" if poster else "print")
    if essay:
        basis += " and the Library's essay on " + ("WPA posters" if essay == "posters" else "photochroms")
    return {
        "id": ident, "title": title, "place": place, "region": region,
        "dateDisplay": when(record["date"]),
        "era": "1930s–1940s" if poster else "1890s–1900s",
        "creator": who(record, poster),
        "medium": "Silkscreen poster" if poster else "Photochrom (colour print made in ink)",
        "kind": "Travel poster" if poster and theme == "See America" else "Poster" if poster else "Photograph",
        "collection": theme,
        "display": f"{SITE}/cards/{ident}-small.jpg", "large": f"{SITE}/cards/{ident}.jpg",
        "lccn": lccn, "sourceUrl": f"https://www.loc.gov/item/{lccn}/",
        "institution": "Library of Congress", "collectionName": holding,
        "rightsStatement": record["rights"], "rightsUrl": "https://www.loc.gov/rr/print/195_copr.html",
        "creditLine": f"Library of Congress, Prints & Photographs Division, {holding}.",
        "downloadable": True, "context": story, "contextBasis": basis + ".",
    }


def order(items):
    """Spreads themes, countries and posters out, so neighbouring days feel different."""
    start = datetime.date.fromisoformat(ANCHOR)
    left = {i["id"]: i for i in items if i["id"] not in SAVED_FOR}
    pins = {i: k for k, i in enumerate(FIRST)}
    for ident, day in PINNED.items():
        d = datetime.date.fromisoformat(f"{start.year}-{day}")
        pins[ident] = (d - start).days
    seats = {k: i for i, k in pins.items()}
    total, out = len(left), []
    posters = sum("oster" in i["kind"] for i in items if i["id"] in left)
    for k in range(total):
        if k in seats:
            out.append(left.pop(seats[k]))
            continue
        # Posters fall at an even rate from the first day to the last.
        due = (k + 1) * posters // total > sum("oster" in o["kind"] for o in out)
        pool = [i for i in left.values() if i["id"] not in pins]
        pool = [i for i in pool if ("oster" in i["kind"]) == due] or pool

        def score(i):
            s = 0
            for back, o in enumerate(reversed(out[-8:]), 1):
                s += (i["collection"] == o["collection"]) * 6 / back + (i["region"] == o["region"]) * 5 / back
                s += (i["place"] == o["place"]) * 12 + (i["title"] == o["title"]) * 20 + (i["creator"] == o["creator"] and "not recorded" not in i["creator"]) * 3 / back
            # Keep each theme running at an even rate to the end.
            same = [j for j in pool if j["collection"] == i["collection"]]
            s -= 14 * len(same) / len(pool)
            if i["id"] in WINTER:
                s += -8 if 8 < k < 59 else 6
            return s

        out.append(left.pop(min(pool, key=lambda i: (round(score(i), 6), i["id"]))["id"]))
    return [i["id"] for i in out]


def main():
    dest = sys.argv[1]
    os.makedirs(f"{dest}/cards", exist_ok=True)
    recs = records()
    items = [item(l, recs[l]) for l in STORIES]
    ids = order(items)
    if "--data-only" not in sys.argv:
        import cv2
        from crop import crop
        for lccn, story in STORIES.items():
            img = crop(lccn)
            cv2.imwrite(f"{dest}/cards/{story[0]}.jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
            f = 640 / max(img.shape[:2])
            small = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
            cv2.imwrite(f"{dest}/cards/{story[0]}-small.jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 82, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
    by = {i["id"]: i for i in items}
    feed = {"items": [by[i] for i in ids], "schedule": {"anchor": ANCHOR, "order": ids}}
    json.dump(feed, open(f"{dest}/cards.json", "w"), ensure_ascii=False, indent=1)
    json.dump({"note": "Finished cards waiting for their own day.", "items": [dict(by[i], day=d) for i, d in SAVED_FOR.items()]}, open(f"{HERE}/held.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
