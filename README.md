# jioffe502.github.io

Welcome to my personal website.

## Adding a gallery photo

Install Pillow once with `python3 -m pip install Pillow` in your Python
environment. From the repo root, run:

```sh
python3 gallery/build_gallery.py ~/Pictures/new-photo.jpg --alt "Tovah asleep on the couch"
```

This appends the photo, creates responsive WebP thumbnails and a larger
click-through image without EXIF/GPS metadata, and updates the gallery HTML.
Commit the updated `gallery/gallery.html`, `gallery/photos.json`, and new
files in `gallery/photos/`. Keep the original photo outside the repository.

To change a photo's alternative text, reorder photos, or change the layout,
edit `gallery/photos.json` and run `python3 gallery/build_gallery.py` again.
Photos are sized by aspect ratio by default. Add `"feature": true` for a
larger spread, or set `"layout"` to `"tile"`, `"tall"`, or `"wide"`.
The deployed site serves the generated files directly; GitHub Pages does not
need Python or an extra build step.
## Analytics

The [GoatCounter dashboard](https://ioffe.goatcounter.com/) shows page views for the home page, gallery, projects, writings, and individual articles. Click events show which navigation, outbound links, and article links people use. An article page view means it was opened, not that it was read to the end. The gallery reports page views, not individual photo opens.

When adding a page, include the same GoatCounter script and give the page a descriptive title. For links worth tracking, use a stable `data-goatcounter-click` ID and a readable `data-goatcounter-title`. GoatCounter skips visits from localhost by default.
