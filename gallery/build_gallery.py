#!/usr/bin/env python3
import argparse
import hashlib
import json
import random
import re
import secrets
from html import escape
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "photos.json"
PAGE = ROOT / "gallery.html"
ASSETS = ROOT / "photos"
START = "                <!-- gallery photos:start -->"
END = "                <!-- gallery photos:end -->"
SPAN_CHOICES = (3, 4, 5)


class Slot(NamedTuple):
    column: int
    span: int
    offset: int
    balance: int

    def area(self, row):
        return f"{row} / {self.column} / auto / span {self.span}"


def available_columns(span, previous, compact, right):
    if previous and span == previous.span:
        return []
    if compact:
        columns = range(max(2, 6 - span), 8 - span) if right else range(1, min(2, 6 - span) + 1)
    elif right:
        columns = range(7, min(13 - span, previous.column + previous.span + 3) + 1)
    else:
        columns = range(1, 8 - span)
    return [column for column in columns if not previous or column != previous.column]


def has_balanced_partner(slot, compact):
    return any(
        abs(slot.balance + span) <= 4 and available_columns(span, slot, compact, right=True)
        for span in SPAN_CHOICES
    )


def place_photo(name, ratio, index, previous, seed, compact):
    rng = random.Random(hashlib.sha256(f"{seed}:{compact}:{name}".encode()).digest())
    right = index % 2 == 1
    direction = 1 if right else -1
    balance = previous.balance if previous else 0
    preferred = 5 if ratio > 1.1 else 3 if ratio < .75 else 4
    choices = {}
    for span in SPAN_CHOICES:
        next_balance = balance + direction * span
        if right and abs(next_balance) > 4:
            continue
        starts = available_columns(span, previous, compact, right)
        if not right:
            starts = [
                column for column in starts
                if has_balanced_partner(Slot(column, span, 0, next_balance), compact)
            ]
        if starts:
            choices[span] = starts

    span = rng.choices(list(choices), weights=[4 - abs(size - preferred) for size in choices])[0]
    offset = rng.randrange(0, 13 if compact else 33, 4)
    return Slot(rng.choice(choices[span]), span, offset, balance + direction * span)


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


def render_photo(photo, index, seed, previous_compact, previous_wide):
    name = photo["name"]
    alt = escape(photo.get("alt", "Tovah"), quote=True)
    small = ASSETS / f"{name}-480.webp"
    large_thumb = ASSETS / f"{name}-960.webp"
    with Image.open(small) as image:
        width, height = image.size
    compact = place_photo(name, width / height, index, previous_compact, seed, compact=True)
    wide = place_photo(name, width / height, index, previous_wide, seed, compact=False)
    sizes = thumbnail_sizes(compact.span, wide.span)
    srcset = f"photos/{small.name} {width}w"
    if large_thumb.exists():
        with Image.open(large_thumb) as image:
            srcset += f", photos/{large_thumb.name} {image.width}w"
    priority = 'loading="eager" fetchpriority="high"' if index == 0 else 'loading="lazy"'
    return compact, wide, f"""                <li class="gallery-item"
                    style="--compact: {compact.area(index + 1)}; --compact-offset: {compact.offset}px;
                           --wide: {wide.area(index // 2 + 1)}; --wide-offset: {wide.offset}px">
                    <a href="photos/{name}-large.webp" data-photo="{name}">
                        <img src="photos/{small.name}" srcset="{srcset}"
                             sizes="{sizes}"
                             width="{width}" height="{height}" alt="{alt}" class="gallery-img"
                             {priority} decoding="async">
                    </a>
                </li>"""


def render_gallery(photos, seed):
    page = PAGE.read_text(encoding="utf-8")
    start = page.index(START) + len(START)
    end = page.index(END, start)
    items = []
    compact = wide = None
    for index, photo in enumerate(photos):
        compact, wide, item = render_photo(photo, index, seed, compact, wide)
        items.append(item)
    rendered = "\n".join(items)
    PAGE.write_text(f"{page[:start]}\n{rendered}\n{page[end:]}", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Add a photo and update the static gallery.")
    parser.add_argument("photo", type=Path, nargs="?", help="path to a JPEG, PNG or WebP photo")
    parser.add_argument("--alt", help="short description of the photo", default="Tovah")
    parser.add_argument("--shuffle", action="store_true", help="re-roll the entire photo layout")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    photos = manifest["photos"]
    seed = manifest.get("seed", "")
    if args.photo:
        name = re.sub(r"[^a-zA-Z0-9_-]+", "-", args.photo.stem).strip("-_")
        if not name or any(name.casefold() == photo["name"].casefold() for photo in photos):
            parser.error("choose a photo with a unique filename containing letters or numbers")
        encode_photo(args.photo, name)
        photos.append({"name": name, "alt": args.alt})
    if args.shuffle:
        seed = secrets.token_hex(8)
        manifest["seed"] = seed
    if args.photo or args.shuffle:
        entries = ",\n".join(f"    {json.dumps(photo, ensure_ascii=False)}" for photo in photos)
        seed_line = f'  "seed": {json.dumps(seed)},\n' if "seed" in manifest else ""
        MANIFEST.write_text(f'{{\n{seed_line}  "photos": [\n{entries}\n  ]\n}}\n', encoding="utf-8")
    render_gallery(photos, seed)


if __name__ == "__main__":
    main()
