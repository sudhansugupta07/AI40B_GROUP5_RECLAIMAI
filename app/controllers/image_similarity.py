import os
from flask import current_app
from PIL import Image
from app.controllers.photo_compare_controller import PhotoCompareController


class ImageSimilarity:
    """Photo similarity (story 10) for the match score. Reuses the Photo comparison maths on saved report photos.
    A report without a photo is simply left out of image scoring (the other factors still count)."""

    _cache = {}
    _tool = PhotoCompareController()

    @classmethod
    def _signature(cls, filename):
        path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
        try:
            key = (path, os.path.getmtime(path))
        except OSError:
            return None
        if key not in cls._cache:
            try:
                with Image.open(path) as opened:
                    image = opened.convert("RGB")
                    cls._cache[key] = (cls._tool._shape_hash(image), cls._tool._colour_histogram(image))
            except Exception:
                return None
        return cls._cache[key]

    @classmethod
    def similarity(cls, first_file, second_file):
        """Returns 0-100, or None when either photo is missing."""
        if not first_file or not second_file:
            return None
        a, b = cls._signature(first_file), cls._signature(second_file)
        if not a or not b:
            return None
        shape = 1 - sum(x != y for x, y in zip(a[0], b[0])) / len(a[0])
        colour = sum(min(x, y) for x, y in zip(a[1], b[1]))
        return round((0.6 * shape + 0.4 * colour) * 100)
