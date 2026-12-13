"""Pull the merch list from the Fourthwall shop into tools/merch.json and site/img.

Run from the repo root:  python3 tools/fetch_merch.py
Then rebuild the page:    python3 tools/build_shop.py

Reads each product's title, price and photo from the page's share tags, so
the carousel matches whatever is listed at shop.foxandmoonrot.com.
"""
import html
import io
import json
import pathlib
import re
import subprocess

from PIL import Image, ImageStat

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOP = "https://shop.foxandmoonrot.com"
OUT = ROOT / "tools" / "merch.json"
IMG = ROOT / "site" / "img"


def get(url, binary=False):
    # curl rather than urllib so the sandbox proxy and CA bundle just work.
    data = subprocess.run(["curl", "-sL", "--compressed", "-m", "30", url],
                          check=True, capture_output=True).stdout
    return data if binary else data.decode("utf-8", "replace")


def meta(page, prop):
    m = re.search(rf'property="{prop}" content="([^"]*)"', page) or \
        re.search(rf'content="([^"]*)" property="{prop}"', page)
    return html.unescape(m.group(1)) if m else None


def square(png_bytes, out_path):
    im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    box = im.getchannel("A").getbbox() or (0, 0, *im.size)
    # Dark garments sit on a pale card, light ones on the site's dark green.
    body = im.crop(box)
    lum = ImageStat.Stat(body.convert("L"), mask=body.getchannel("A")).mean[0]
    bg = "#d9d3c7" if lum < 90 else "#151c17"
    side = int(max(box[2] - box[0], box[3] - box[1]) * 1.08)
    canvas = Image.new("RGBA", (side, side), bg)
    canvas.alpha_composite(body, ((side - body.width) // 2, (side - body.height) // 2))
    canvas.convert("RGB").resize((800, 800), Image.LANCZOS).save(out_path, quality=84, optimize=True, progressive=True)


def main():
    home = get(SHOP + "/")
    slugs = sorted(set(re.findall(r'/products/([a-z0-9-]+)"', home)))
    items = []
    for slug in slugs:
        page = get(f"{SHOP}/products/{slug}")
        title, price, image = meta(page, "og:title"), meta(page, "og:price:amount"), meta(page, "og:image")
        if not (title and price and image):
            print(f"skipped {slug}: missing title, price or photo")
            continue
        name = f"merch-{slug}.jpg"
        square(get(image, binary=True), IMG / name)
        items.append({"slug": slug, "name": title, "price": float(price),
                      "url": f"{SHOP}/products/{slug}", "photo": name})
        print(f"{title}  ${float(price):.2f}")
    OUT.write_text(json.dumps(items, indent=2) + "\n")
    print(f"{len(items)} merch items -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
