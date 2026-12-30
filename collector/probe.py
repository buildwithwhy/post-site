"""One-off check: can GitHub read the Library of Congress data feed?"""
import json, time, urllib.request, urllib.error

AGENT = "PostFromAnotherTime/1.0 (+https://post.hopperlace.tech; post@hopperlace.tech)"
URLS = {
    "search": "https://www.loc.gov/collections/photochrom-prints/?fo=json&c=5&at=results,pagination",
    "posters": "https://www.loc.gov/collections/works-progress-administration-posters/?fo=json&c=5&at=results,pagination",
    "item": "https://www.loc.gov/item/2002696416/?fo=json&at=item,resources",
    "image": "https://tile.loc.gov/storage-services/service/pnp/ppmsc/08000/08045r.jpg",
}
out = {}
for name, url in URLS.items():
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            body, kind = r.read(), r.headers.get("Content-Type", "")
            out[name] = {"status": r.status, "type": kind, "bytes": len(body)}
            if "json" in kind:
                out[name]["body"] = json.loads(body)
            elif "html" in kind:
                out[name]["start"] = body[:300].decode("utf8", "replace")
    except urllib.error.HTTPError as e:
        out[name] = {"status": e.code, "type": e.headers.get("Content-Type", ""), "start": e.read()[:300].decode("utf8", "replace")}
    except Exception as e:
        out[name] = {"error": repr(e)}
    time.sleep(5)
json.dump(out, open("collector/probe.json", "w"), indent=1, ensure_ascii=False)
