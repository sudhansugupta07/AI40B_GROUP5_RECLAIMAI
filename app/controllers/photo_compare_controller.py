import io
import time
from flask import render_template, request
from PIL import Image, ImageOps


class PhotoCompareController:
    """Sprint 3 - Story 3.3 Photo comparison. Images are read in memory only - nothing is saved."""

    ALLOWED_TYPES = {"image/jpeg", "image/png"}
    NEAR_IDENTICAL = 90         # similarity at or above this is a high-confidence candidate
    SIMILAR = 70
    HASH_SIZE = 16

    # ---------- helpers ----------

    def _shape_hash(self, image):
        """Difference hash: does each pixel get darker than its right-hand neighbour?"""
        size = self.HASH_SIZE
        grey = ImageOps.grayscale(image).resize((size + 1, size), Image.LANCZOS)
        pixels = list(grey.getdata())
        return [pixels[row * (size + 1) + col] > pixels[row * (size + 1) + col + 1]
                for row in range(size) for col in range(size)]

    def _colour_histogram(self, image):
        """Fixed 4x4x4 RGB bins, so any two images are always comparable."""
        bins = [0] * 64
        for red, green, blue in image.convert("RGB").resize((64, 64)).getdata():
            bins[(red // 64) * 16 + (green // 64) * 4 + (blue // 64)] += 1
        total = sum(bins) or 1
        return [count / total for count in bins]

    def compare_images(self, first_bytes, second_bytes):
        first = Image.open(io.BytesIO(first_bytes)).convert("RGB")
        second = Image.open(io.BytesIO(second_bytes)).convert("RGB")

        hash_a, hash_b = self._shape_hash(first), self._shape_hash(second)
        shape = 1 - sum(x != y for x, y in zip(hash_a, hash_b)) / len(hash_a)
        colour = sum(min(x, y) for x, y in zip(self._colour_histogram(first), self._colour_histogram(second)))
        overall = round((0.6 * shape + 0.4 * colour) * 100, 1)

        if overall >= self.NEAR_IDENTICAL:
            verdict = "Near-identical - high-confidence candidate"
        elif overall >= self.SIMILAR:
            verdict = "Visually similar"
        else:
            verdict = "Different items"
        return {"similarity": overall, "shape": round(shape * 100, 1), "colour": round(colour * 100, 1),
                "near_identical": overall >= self.NEAR_IDENTICAL, "verdict": verdict}

    def _validate(self, photo_a, photo_b):
        if not photo_a or not photo_b or not photo_a.filename or not photo_b.filename:
            return "Both photos are needed. An item without a photo is scored on text, location and time only."
        if photo_a.mimetype not in self.ALLOWED_TYPES or photo_b.mimetype not in self.ALLOWED_TYPES:
            return "Only JPEG or PNG images are supported."
        return None

    # ---------- actions ----------

    def index(self):
        result, error = None, None
        if request.method == "POST":
            started = time.time()
            photo_a, photo_b = request.files.get("photo_a"), request.files.get("photo_b")
            error = self._validate(photo_a, photo_b)
            if not error:
                try:
                    result = self.compare_images(photo_a.read(), photo_b.read())
                    result["seconds"] = round(time.time() - started, 2)
                except Exception:
                    error = "Could not read one of the images."
        return render_template("photo_compare.html", result=result, error=error)
        