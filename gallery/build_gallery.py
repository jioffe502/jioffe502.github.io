#!/usr/bin/env python3
import argparse
import hashlib
import json
import random
import re
import secrets
from html import escape
from pathlib import Path
from textwrap import indent

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "photos.json"
PAGE = ROOT / "gallery.html"
ASSETS = ROOT / "photos"
START = "                <!-- gallery photos:start -->"
END = "                <!-- gallery photos:end -->"


def layout_random(seed, name):
    return random.Random(hashlib.sha256(f"{seed}:{name}".encode()).digest())


def group_sizes(photos, seed):
    sizes = []
    index = 0
    while index < len(photos):
        remaining = len(photos) - index
        rng = layout_random(seed, photos[index]["name"])
        size = remaining if remaining <= 3 else 2 if remaining == 4 else rng.choice((2, 3))
        sizes.append(size)
        index += size
    return sizes


def thumbnail_sizes(compact_span, wide_span, compact_fraction=1, wide_fraction=1):
    capped = ((1080 + 24) * wide_span / 12 - 24) * wide_fraction
    return (
        f"(min-width: 1112px) {capped:g}px, "
        f"(min-width: 800px) calc(((100vw - 8px) * {wide_span} / 12 - 24px) * {wide_fraction}), "
        f"calc(((100vw - 16px) * {compact_span} / 6 - 16px) * {compact_fraction})"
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


def render_photo(photo, sizes, eager=False):
    name = photo["name"]
    alt = escape(photo.get("alt", "Tovah"), quote=True)
    small = ASSETS / f"{name}-480.webp"
    large_thumb = ASSETS / f"{name}-960.webp"
    with Image.open(small) as image:
        width, height = image.size
    srcset = f"photos/{small.name} {width}w"
    if large_thumb.exists():
        with Image.open(large_thumb) as image:
            srcset += f", photos/{large_thumb.name} {image.width}w"
    priority = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return f"""<a href="photos/{name}-large.webp" data-photo="{name}">
    <img src="photos/{small.name}" srcset="{srcset}"
         sizes="{sizes}"
         width="{width}" height="{height}" alt="{alt}" class="gallery-img"
         {priority} decoding="async">
</a>"""


def render_cluster(photos, seed, right, first):
    anchor, *companions = photos
    rng = layout_random(seed, anchor["name"])
    with Image.open(ASSETS / f'{anchor["name"]}-480.webp') as image:
        ratio = image.width / image.height
    wide_span = 5 if ratio < .6 else rng.choice((5, 6)) if ratio < 1 else rng.choice((6, 7))
    compact_span = rng.choice((4, 5))
    lane_wide = min(11 - wide_span, rng.choice((4, 5)))
    lane_compact = 5 if len(companions) == 2 else min(compact_span, rng.choice((4, 5)))

    left_span = lane_wide if right else wide_span
    spare = 12 - wide_span - lane_wide
    left = 1 + rng.randrange(min(1, spare - 1) + 1)
    right_column = left + left_span + rng.randint(1, min(2, spare - left + 1))
    anchor_wide, lane_column = (right_column, left) if right else (left, right_column)
    anchor_compact = 7 - compact_span if right else 1
    lane_mobile = 1 if right else 7 - lane_compact
    stagger = rng.randrange(0, 33, 8)
    side = "right" if right else "left"
    anchor_photo = render_photo(anchor, thumbnail_sizes(compact_span, wide_span), eager=first)
    items = []
    for index, companion in enumerate(companions):
        photo_rng = layout_random(seed, companion["name"])
        compact_width = photo_rng.choice((42, 46)) if len(companions) == 2 else photo_rng.choice((72, 82, 92))
        wide_width = photo_rng.choice((72, 84, 96))
        sizes = thumbnail_sizes(lane_compact, lane_wide, compact_width / 100, wide_width / 100)
        side_class = " gallery-companion--offset" if bool(index) != right else ""
        photo_html = indent(render_photo(companion, sizes), " " * 8)
        shift = photo_rng.randrange(0, 13, 4)
        items.append(f"""    <li class="gallery-companion{side_class}"
        style="--compact-width: {compact_width}%; --wide-width: {wide_width}%; --shift: {shift}px">
{photo_html}
    </li>""")
    cluster_items = "\n".join(items)
    return f"""<li class="gallery-cluster gallery-cluster--{side}"
    style="--anchor-compact: {anchor_compact} / span {compact_span}; --anchor-wide: {anchor_wide} / span {wide_span};
           --lane-compact: {lane_mobile} / span {lane_compact}; --lane-wide: {lane_column} / span {lane_wide};
           --stagger: {stagger}px">
    <div class="gallery-anchor">
{indent(anchor_photo, " " * 8)}
    </div>
    <ul class="gallery-companions" role="list">
{indent(cluster_items, " " * 4)}
    </ul>
</li>"""


def render_gallery(photos, seed, groups):
    page = PAGE.read_text(encoding="utf-8")
    start = page.index(START) + len(START)
    end = page.index(END, start)
    items = []
    index = 0
    start_right = layout_random(seed, "anchor-side").choice((False, True))
    for cluster, size in enumerate(groups):
        right = bool(cluster % 2) != start_right
        item = render_cluster(photos[index:index + size], seed, right, first=index == 0)
        items.append(indent(item, " " * 16))
        index += size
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
    groups = manifest.get("clusters")
    save_manifest = groups is None or sum(groups) != len(photos)
    if save_manifest:
        groups = group_sizes(photos, seed)
    if args.photo:
        name = re.sub(r"[^a-zA-Z0-9_-]+", "-", args.photo.stem).strip("-_")
        if not name or any(name.casefold() == photo["name"].casefold() for photo in photos):
            parser.error("choose a photo with a unique filename containing letters or numbers")
        encode_photo(args.photo, name)
        photos.append({"name": name, "alt": args.alt})
        tail = (groups.pop() if groups else 0) + 1
        groups.extend((2, 2) if tail == 4 else (tail,))
    if args.shuffle:
        seed = secrets.token_hex(8)
        manifest["seed"] = seed
        groups = group_sizes(photos, seed)
    if save_manifest or args.photo or args.shuffle:
        entries = ",\n".join(f"    {json.dumps(photo, ensure_ascii=False)}" for photo in photos)
        seed_line = f'  "seed": {json.dumps(seed)},\n' if "seed" in manifest else ""
        group_line = f'  "clusters": {json.dumps(groups)},\n'
        MANIFEST.write_text(f'{{\n{seed_line}{group_line}  "photos": [\n{entries}\n  ]\n}}\n', encoding="utf-8")
    render_gallery(photos, seed, groups)


if __name__ == "__main__":
    main()
