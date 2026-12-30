"""Reads the Library of Congress data feed politely.

Limit: 20 requests a minute, or we are blocked for an hour.
https://www.loc.gov/apis/json-and-yaml/working-within-limits/
"""
import json
import time
import urllib.error
import urllib.request

AGENT = "PostFromAnotherTime/1.0 (+https://post.hopperlace.tech; post@hopperlace.tech)"
PAUSE = 5  # seconds between requests: at most 12 a minute


class Refused(Exception):
    """The Library asked us to stop. Stop at once and try on another day."""


def get(url, pause=PAUSE):
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for attempt in range(3):
        time.sleep(pause * (attempt + 1))
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return response.read(), response.headers.get("Content-Type", "")
        except urllib.error.HTTPError as error:
            if error.code in (403, 429):
                raise Refused(f"{error.code} for {url}") from error
            if error.code < 500 or attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise


def get_json(url):
    body, kind = get(url)
    if "json" not in kind:
        raise Refused(f"expected data but got {kind} for {url}")
    return json.loads(body)


def as_list(value):
    return value if isinstance(value, list) else [value] if value else []


def compact(result):
    """The parts of a catalogue record we use, word for word."""
    item = result.get("item") or {}
    images = [u.split("#")[0] for u in as_list(result.get("image_url"))]
    pick = lambda end: next((u for u in images if u.endswith(end)), None)
    record = {
        "lccn": item.get("id") or result.get("library_of_congress_control_number"),
        "title": item.get("title") or result.get("title"),
        "created": item.get("created_published") or item.get("date"),
        "date": item.get("date"),
        "creators": [f"{c.get('title')} ({c.get('role')})" if c.get("role") else c.get("title") for c in as_list(item.get("creators"))],
        "medium": as_list(item.get("medium")),
        "summary": item.get("summary"),
        "description": as_list(result.get("description")),
        "notes": as_list(item.get("notes")),
        "subjects": as_list(item.get("subject_headings")) or as_list(item.get("subjects")),
        "genre": as_list(item.get("genre")),
        "places": [p.get("title") for p in as_list(item.get("place")) if isinstance(p, dict)],
        "partOf": item.get("part_of"),
        "rights": item.get("rights_information") or item.get("rights_advisory"),
        "restricted": result.get("access_restricted"),
        "display": pick("r.jpg"),
        "large": pick("v.jpg"),
    }
    return {k: v for k, v in record.items() if v not in (None, [], "")}
