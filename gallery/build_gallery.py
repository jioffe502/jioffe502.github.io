#!/usr/bin/env python3
import argparse
import json
import re
from html import escape
from pathlib import Path

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "photos.json"
PAGE = ROOT / "gallery.html"
ASSETS = ROOT / "photos"
START = "                <!-- gallery photos:start -->"
END = "                <!-- gallery photos:end -->"
SIZES = {
    "single": "(min-width: 1112px) 170px, (min-width: 1024px) calc((100vw - 92px) / 6), "
    "(min-width: 640px) calc((100vw - 68px) / 4), calc((100vw - 44px) / 2)",
    "double": "(min-width: 1112px) 352px, (min-width: 1024px) calc((100vw - 56px) / 3), "
    "(min-width: 640px) calc((100vw - 44px) / 2), calc(100vw - 32px)",
    "feature": "(min-width: 1112px) 534px, (min-width: 640px) calc((100vw - 44px) / 2), "
    "calc(100vw - 32px)",
}


def encode_photo(source, name):
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original)
        profile = image.info.get("icc_profile") if image.mode in ("RGB", "RGBA") else None
        image = image.convert("RGBA" if image.has_transparency_data else "RGB")
        image.thumbnail((1800, 1800), Image.Resampling.LANCZOS)

    ASSETS.mkdir(exist_ok=True)
    color = {"icc_profile": profile} if profile else {}
    image.save(ASSETS / f"{name}-large.webp", quality=83, method=6, **color)
    for width in (480, 960):
        if width == 960 and image.width <= 480:
            break
        thumbnail = image.copy()
        thumbnail.thumbnail((width, image.height), Image.Resampling.LANCZOS)
        thumbnail.save(ASSETS / f"{name}-{width}.webp", quality=76, method=6, **color)


def render_photo(photo, first):
    name = photo["name"]
    alt = escape(photo.get("alt", "Tovah"), quote=True)
    small = ASSETS / f"{name}-480.webp"
    large_thumb = ASSETS / f"{name}-960.webp"
    with Image.open(small) as image:
        width, height = image.size
    if photo.get("feature"):
        layout = "feature-portrait" if height > width else "feature-landscape"
        sizes = SIZES["feature"]
    else:
        layout = photo.get("layout", "wide" if width > height else "tall" if width / height < .8 else "tile")
        sizes = SIZES["double" if layout == "wide" else "single"]
    srcset = f"photos/{small.name} {width}w"
    if large_thumb.exists():
        with Image.open(large_thumb) as image:
            srcset += f", photos/{large_thumb.name} {image.width}w"
    priority = 'loading="eager" fetchpriority="high"' if first else 'loading="lazy"'
    return f"""                <li class="gallery-item gallery-item--{layout}">
                    <a href="photos/{name}-large.webp" data-photo="{name}">
                        <img src="photos/{small.name}" srcset="{srcset}"
                             sizes="{sizes}"
                             width="{width}" height="{height}" alt="{alt}" class="gallery-img"
                             {priority} decoding="async">
                    </a>
                </li>"""


def render_gallery(photos):
    page = PAGE.read_text(encoding="utf-8")
    start = page.index(START) + len(START)
    end = page.index(END, start)
    items = "\n".join(render_photo(photo, first=i == 0) for i, photo in enumerate(photos))
    PAGE.write_text(f"{page[:start]}\n{items}\n{page[end:]}", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Add a photo and update the static gallery.")
    parser.add_argument("photo", type=Path, nargs="?", help="path to a JPEG, PNG or WebP photo")
    parser.add_argument("--alt", help="short description of the photo", default="Tovah")
    args = parser.parse_args()
    photos = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.photo:
        name = re.sub(r"[^a-zA-Z0-9_-]+", "-", args.photo.stem).strip("-_")
        if not name or any(name.casefold() == photo["name"].casefold() for photo in photos):
            parser.error("choose a photo with a unique filename containing letters or numbers")
        encode_photo(args.photo, name)
        photos.append({"name": name, "alt": args.alt})
        entries = ",\n".join(f"  {json.dumps(photo, ensure_ascii=False)}" for photo in photos)
        MANIFEST.write_text(f"[\n{entries}\n]\n", encoding="utf-8")
    render_gallery(photos)


if __name__ == "__main__":
    main()
