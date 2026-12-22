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

To change a photo's alternative text or reorder photos, edit
`gallery/photos.json` and run `python3 gallery/build_gallery.py` again.
The deployed site serves the generated files directly; GitHub Pages does not
need Python or an extra build step.