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
WIDE_ROWS = (((1, 5), (8, 4)), ((3, 4), (9, 3)), ((1, 3), (5, 3), (10, 3)), ((2, 5), (9, 4)))
COMPACT_ROWS = (((1, 5),), ((3, 4),), ((1, 3), (5, 2)), ((2, 4),), ((1, 2), (4, 3)), ((1, 5),), ((2, 5),))


def grid_slot(rows, index):
    slots = [(row, column, span) for row, cells in enumerate(rows, 1) for column, span in cells]
    repeat, slot = divmod(index, len(slots))
    row, column, span = slots[slot]
    return f"{row + repeat * len(rows)} / {column} / auto / span {span}", span


def thumbnail_sizes(compact_span, wide_span):
    capped = (1080 + 24) * wide_span // 12 - 24
    return (
        f"(min-width: 1112px) {capped}px, "
        f"(min-width: 800px) calc((100vw - 8px) * {wide_span} / 12 - 24px), "
        f"calc((100vw - 16px) * {compact_span} / 6 - 16px)"
    )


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


def render_photo(photo, index):
    name = photo["name"]
    alt = escape(photo.get("alt", "Tovah"), quote=True)
    small = ASSETS / f"{name}-480.webp"
    large_thumb = ASSETS / f"{name}-960.webp"
    with Image.open(small) as image:
        width, height = image.size
    compact, compact_span = grid_slot(COMPACT_ROWS, index)
    wide, wide_span = grid_slot(WIDE_ROWS, index)
    sizes = thumbnail_sizes(compact_span, wide_span)
    srcset = f"photos/{small.name} {width}w"
    if large_thumb.exists():
        with Image.open(large_thumb) as image:
            srcset += f", photos/{large_thumb.name} {image.width}w"
    priority = 'loading="eager" fetchpriority="high"' if index == 0 else 'loading="lazy"'
    return f"""                <li class="gallery-item" style="--compact: {compact}; --wide: {wide}">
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
    items = "\n".join(render_photo(photo, index) for index, photo in enumerate(photos))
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
