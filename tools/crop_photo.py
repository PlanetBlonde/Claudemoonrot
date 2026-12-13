"""Turn a phone photo into an 800x800 listing image for site/img.

usage: python3 tools/crop_photo.py SRC OUT CX CY SIDE
  CX, CY  centre of the crop, as fractions of the photo's width and height
  SIDE    size of the square, as a fraction of the photo's width; above 1.0
          the photo is widened by mirroring its edges so a tall item fits
"""
import sys

from PIL import Image, ImageEnhance, ImageOps, ImageStat


def crop(src, out, cx, cy, side_w):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    w, h = im.size
    side = int(side_w * w)
    if side > w:
        pad = (side - w) // 2 + 2
        wide = Image.new("RGB", (w + 2 * pad, h))
        wide.paste(im.crop((0, 0, pad, h)).transpose(Image.FLIP_LEFT_RIGHT), (0, 0))
        wide.paste(im, (pad, 0))
        wide.paste(im.crop((w - pad, 0, w, h)).transpose(Image.FLIP_LEFT_RIGHT), (pad + w, 0))
        im, w = wide, wide.width
        cxp = w // 2
    else:
        cxp = int(cx * w)
    side = min(side, w, h)
    cyp = int(cy * h)
    left = max(0, min(w - side, cxp - side // 2))
    top = max(0, min(h - side, cyp - side // 2))
    im = im.crop((left, top, left + side, top + side))
    # Pull out about half of a warm indoor colour cast (partial grey-world balance).
    r, g, b = ImageStat.Stat(im).mean
    avg = (r + g + b) / 3
    gains = [1 + 0.5 * (avg / c - 1) for c in (r, g, b)]
    im = Image.merge("RGB", [ch.point(lambda v, k=k: min(255, int(v * k))) for ch, k in zip(im.split(), gains)])
    im = ImageEnhance.Contrast(im).enhance(1.08)
    im = ImageEnhance.Sharpness(im).enhance(1.2)
    im.resize((800, 800), Image.LANCZOS).save(out, quality=82, optimize=True, progressive=True)


if __name__ == "__main__":
    crop(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6]))
