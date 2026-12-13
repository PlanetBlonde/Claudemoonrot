"""Rebuild the crystal shelf in site/index.html from tools/products.json.

Run from the repo root:  python3 tools/build_shop.py
Everything between <!-- shop:start --> and <!-- shop:end --> is replaced.
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "site" / "index.html"
DATA = ROOT / "tools" / "products.json"
CATALOG = ROOT / "site" / "catalog.json"
MERCH = ROOT / "tools" / "merch.json"

SHAPES = {
    "tower": '<path d="M50 6 L68 26 L68 112 L32 112 L32 26 Z"/><path d="M32 26 H68 M50 6 V26"/>',
    "palm": '<ellipse cx="50" cy="60" rx="36" ry="27" transform="rotate(-18 50 60)"/><path d="M28 54 q16 -14 40 -8" />',
}


def shot(item):
    photos = item.get("photos") or []
    if not photos:
        return (f'<svg class="ph" viewBox="0 0 100 120" aria-hidden="true" style="--tint:{item["tint"]}">'
                f'{SHAPES[item["shape"]]}</svg>\n            <span class="soon">photo soon</span>')
    alt = html.escape(item["alt"])
    out = f'<img src="img/{photos[0]}" alt="{alt}" width="800" height="800" loading="lazy">'
    if len(photos) > 1:
        # Second angle fades in on hover; decorative, so screen readers skip it.
        out += f'\n            <img class="alt" src="img/{photos[1]}" alt="" width="800" height="800" loading="lazy">'
    return out


def card(item):
    price = f'${item["price"]}' if item.get("price") is not None else "Price soon"
    link = item.get("link")
    if link:
        buy = f'<a class="buy" href="{link}" target="_blank" rel="noopener">Buy &#8599;</a>'
    elif item.get("price") is not None and item.get("stock", 0) > 0:
        buy = f'<button class="buy add" type="button" data-id="{item["id"]}">Add to bag</button>'
    else:
        buy = '<span class="buy off">Sold out</span>'
    return f'''        <article class="product reveal" data-id="{item["id"]}">
          <div class="shot">
            {shot(item)}
          </div>
          <div class="info">
            <p class="kind">{item["kind"]}</p>
            <h3>{html.escape(item["name"])}</h3>
            <p>{html.escape(item["desc"])}</p>
            <div class="buyrow"><span class="price">{price}</span>{buy}</div>
          </div>
        </article>
'''


def merch_card(item):
    # Fourthwall titles end in "(Dark)" or "(Light)"; the photo already shows the colour.
    name = re.sub(r"\s*\((dark|light)\)\s*$", "", item["name"], flags=re.I)
    kind = "Hoodie" if "hoodie" in name.lower() else "Tee" if "tee" in name.lower() else "Merch"
    return f'''        <article class="product car-item">
          <a class="shot" href="{item["url"]}" target="_blank" rel="noopener" tabindex="-1">
            <img src="img/{item["photo"]}" alt="{html.escape(item["name"])}" width="800" height="800" loading="lazy">
          </a>
          <div class="info">
            <p class="kind">{kind} &middot; made to order</p>
            <h3>{html.escape(name)}</h3>
            <div class="buyrow"><span class="price">${item["price"]:.2f}</span><a class="buy" href="{item["url"]}" target="_blank" rel="noopener">Buy &#8599;</a></div>
          </div>
        </article>
'''


def replace_between(page, tag, body):
    new, n = re.subn(rf"(<!-- {tag}:start -->\n).*?(\s*<!-- {tag}:end -->)",
                     lambda m: m.group(1) + body.rstrip("\n") + m.group(2), page, flags=re.S)
    if n != 1:
        raise SystemExit(f"{tag} markers not found in index.html")
    return new


def build():
    groups = json.loads(DATA.read_text())
    # "hidden": true keeps a listing in products.json but off the site and out of checkout.
    for g in groups:
        g["items"] = [i for i in g["items"] if not i.get("hidden")]
    groups = [g for g in groups if g["items"]]
    parts = []
    for g in groups:
        parts.append(f'      <h3 class="shelf">{html.escape(g["group"])}</h3>\n      <div class="products">\n')
        parts.extend(card(i) for i in g["items"])
        parts.append("      </div>\n")
    page = replace_between(PAGE.read_text(), "shop", "".join(parts))
    merch = json.loads(MERCH.read_text()) if MERCH.exists() else []
    page = replace_between(page, "merch", "".join(merch_card(m) for m in merch))
    PAGE.write_text(page)
    # Server-side price list: checkout.php charges from this, never from the browser.
    catalog = {i["id"]: {"name": i["name"], "price": i["price"], "stock": i.get("stock", 0),
                         "image": (i.get("photos") or [None])[0]}
               for g in groups for i in g["items"] if i.get("price") is not None and not i.get("link")}
    CATALOG.write_text(json.dumps(catalog, indent=2) + "\n")
    print(f"built {sum(len(g['items']) for g in groups)} listings in {len(groups)} groups")


if __name__ == "__main__":
    build()
