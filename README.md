# jioffe502.github.io

Welcome to my personal website.

The gallery is at [jacobioffe.com/tovah](https://www.jacobioffe.com/tovah/),
and Writings is at [jacobioffe.com/writings](https://www.jacobioffe.com/writings/).

## Updating styles

After adding or changing Tailwind classes or colors, run `sh build-css.sh`
with Node.js and npm installed, then commit the regenerated
`static/tailwind.css`. The script pins Tailwind CSS 3.4.17; GitHub Pages
serves the committed stylesheet without running a build.

## Adding a gallery photo

Install Pillow once with `python3 -m pip install Pillow` in your Python
environment. From the repo root, run:

```sh
python3 tovah/build_gallery.py ~/Pictures/new-photo.jpg --alt "Tovah asleep on the couch"
```

This appends the photo, creates responsive WebP thumbnails and a larger
click-through image without EXIF/GPS metadata, and updates the gallery HTML.
Commit the updated `tovah/index.html`, `tovah/photos.json`, and new
files in `tovah/photos/`. Keep the original photo outside the repository.

To change a photo's alternative text or reorder photos, edit
`tovah/photos.json` and run `python3 tovah/build_gallery.py` again.
The generator groups photos into small clusters. Adding a photo only
rearranges the last cluster. To re-roll the entire arrangement, run
`python3 tovah/build_gallery.py --shuffle` and commit the updated manifest
and HTML. The manifest's seed makes the new layout reproducible.
The deployed site serves the generated files directly; GitHub Pages does not
need Python or an extra build step.
## Analytics

The [GoatCounter dashboard](https://ioffe.goatcounter.com/) shows page views for the home page, gallery, projects, writings, and individual articles. Click events show which navigation, outbound links, and article links people use. An article page view means it was opened, not that it was read to the end. The gallery reports page views, not individual photo opens.

When adding a page, include the same GoatCounter script and give the page a descriptive title. For links worth tracking, use a stable `data-goatcounter-click` ID and a readable `data-goatcounter-title`. GoatCounter skips visits from localhost by default.
