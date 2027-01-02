"""Makes the page and preview picture for sending each card. Run: python3 tools/make_send_pages.py [--pictures to redo the pictures too]

c/<id>/index.html  what someone sees when they're sent that card
c/<id>/card.jpg    the picture chat apps show beside the link (1200 x 630)
c/shapes.json      each card's width divided by its height
"""
import html
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

SITE = "https://post.hopperlace.tech"

# On launch day, fill these in and run this again: every page then gets download buttons.
APP_STORE = ""  # https://apps.apple.com/app/id6855287952
GOOGLE_PLAY = ""  # https://play.google.com/store/apps/details?id=ai.hopperlace.postfromanothertime


def shape(img):
    r = img.width / img.height
    return round(min(max(r, 1.25), 1.5) if r >= 1 else min(max(r, 0.62), 0.8), 3)


def preview(img, ratio, path):
    """The card lying on the app's red, a little crooked, cut to the same shape as on the page."""
    S = 2
    base = Image.new("RGB", (1200 * S, 630 * S), "#8f3527")
    h = (530 if ratio >= 1 else 580) * S
    w = int(h * ratio)
    edge = int(h * 0.028)
    iw, ih = w - 2 * edge, h - 2 * edge
    k = max(iw / img.width, ih / img.height)
    pic = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    left, top = (pic.width - iw) // 2, (pic.height - ih) // 2
    card = Image.new("RGBA", (w, h), "#f7ecd0")
    card.paste(pic.crop((left, top, left + iw, top + ih)), (edge, edge))
    card = card.rotate(2.2, expand=True, resample=Image.BICUBIC)
    x, y = (base.width - card.width) // 2, (base.height - card.height) // 2
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    shadow.paste((40, 15, 8, 130), (x, y + 10 * S), card.getchannel("A"))
    base.paste(shadow.filter(ImageFilter.GaussianBlur(14 * S)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(14 * S)))
    base.paste(card, (x, y), card)
    base.resize((1200, 630), Image.LANCZOS).save(path, quality=82, optimize=True, progressive=True)


PAGE = open("tools/send_page.html").read()


def app_parts():
    """The download buttons, or what stands in for them until the app is out."""
    links = [(APP_STORE, "Download for iPhone"), (GOOGLE_PLAY, "Download for Android")]
    get = "".join(f'<a class="btn" href="{u}">{t}</a>' for u, t in links if u)
    out = bool(get)
    nudge = lambda ident, hidden: (f'<a class="nudge" id="{ident}" href="#app"{hidden}><img src="/icon.png" alt="" width="44" height="44">'
                                   f'<span><b>Get a card like this every day</b>{"Download the app" if out else "See the app, coming soon"}</span></a>')
    return {"GET": get or '<a class="btn" href="/">See the app</a><span>Coming soon to iPhone and Android</span>',
            "NUDGE": nudge("nudge", " hidden"), "NUDGE_SENT": nudge("nudge-sent", " hidden"),
            "BANNER": '<meta name="apple-itunes-app" content="app-id=6855287952">\n' if APP_STORE else ""}


def main():
    shapes, parts = {}, app_parts()
    for i in json.load(open("cards.json"))["items"]:
        ident = i["id"]
        os.makedirs(f"c/{ident}", exist_ok=True)
        img = Image.open(f"cards/{ident}.jpg").convert("RGB")
        shapes[ident] = shape(img)
        if not os.path.exists(f"c/{ident}/card.jpg") or "--pictures" in sys.argv:
            preview(img, shapes[ident], f"c/{ident}/card.jpg")
        data = json.dumps({"id": ident, "title": i["title"], "ar": shapes[ident]}, ensure_ascii=False).replace("<", "\\u003c")
        e = lambda k: html.escape(i[k])
        page = PAGE
        for key, value in {"URL": f"{SITE}/c/{ident}/", "ID": ident, "TITLE": e("title"), "PLACE": e("place"), "DATE": e("dateDisplay"), "STORY": e("context"),
                           "CREATOR": e("creator"), "CREDIT": e("creditLine"), "SOURCE": e("sourceUrl"), "DATA": data, **parts}.items():
            page = page.replace("{{" + key + "}}", value)
        assert "{{" not in page
        open(f"c/{ident}/index.html", "w").write(page)
    json.dump(shapes, open("c/shapes.json", "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
