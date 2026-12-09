import io
import re
from flask import render_template, request, flash, redirect, url_for
from PIL import Image
from app.controllers.sample_data import SampleData


class AttributeExtractionController:
    """Sprint 2 - Story 3.2 Attribute extraction.

    Reads colour, brand, model and distinguishing marks from the description (works with text alone)
    and the dominant colour from a photo when one is uploaded. Rule-based for now.
    """

    COLOURS = {
        "black": (20, 20, 20), "white": (240, 240, 240), "red": (200, 30, 30), "blue": (30, 60, 200),
        "green": (30, 150, 60), "yellow": (240, 210, 40), "grey": (128, 128, 128), "brown": (110, 70, 40),
        "pink": (240, 130, 180), "purple": (130, 50, 160), "orange": (240, 130, 30),
    }
    COLOUR_ALIASES = {"gray": "grey", "silver": "grey", "golden": "yellow", "gold": "yellow"}

    BRANDS = ["samsung", "apple", "iphone", "xiaomi", "redmi", "oneplus", "oppo", "vivo", "realme", "dell",
              "hp", "lenovo", "asus", "acer", "sony", "nike", "adidas", "puma", "wildcraft", "casio",
              "fossil", "jbl", "boat"]

    CATEGORIES = {
        "Phone": ["phone", "mobile", "iphone", "smartphone", "galaxy", "redmi"],
        "Laptop": ["laptop", "macbook", "notebook", "thinkpad"],
        "Bag": ["bag", "backpack", "rucksack", "handbag", "purse"],
        "Wallet": ["wallet", "cardholder"],
        "Documents": ["passport", "citizenship", "licence", "license", "document", "id card", "certificate"],
        "Keys": ["key", "keys", "keychain", "keyring"],
        "Watch": ["watch", "smartwatch"],
        "Earphones": ["earphone", "earbuds", "airpods", "headphone"],
    }

    MODEL_PATTERN = re.compile(
        r"\b(galaxy\s?[a-z]?\d{1,3}\w*|iphone\s?\d{1,2}\s?(?:pro max|pro|plus|mini)?|"
        r"redmi\s?(?:note\s?)?\d+\w*|macbook\s?(?:air|pro)?|thinkpad\s?\w*|airpods\s?(?:pro|max)?)\b",
        re.I,
    )
    MARK_PATTERN = (r"(scratch(?:es|ed)?|crack(?:ed)?|sticker|dent(?:ed)?|engraved|initials?|"
                    r"keychain|torn|stain(?:ed)?|broken|name tag)")

    # ---------- helpers ----------

    def _image_colour(self, data):
        """Nearest named colour to the average colour of the photo."""
        image = Image.open(io.BytesIO(data)).convert("RGB").resize((32, 32))
        pixels = list(image.getdata())
        average = tuple(sum(p[i] for p in pixels) // len(pixels) for i in range(3))
        return min(self.COLOURS,
                   key=lambda name: sum((a - b) ** 2 for a, b in zip(average, self.COLOURS[name])))

    def _find_colours(self, words):
        colours = []
        for word in words:
            word = self.COLOUR_ALIASES.get(word, word)
            if word in self.COLOURS and word not in colours:
                colours.append(word)
        return colours

    def _find_category(self, lowered, words):
        for category, keywords in self.CATEGORIES.items():
            if any((k in words) or (" " in k and k in lowered) for k in keywords):
                return category
        return "Other"

    def _find_marks(self, lowered):
        marks = [m.strip() for m in re.findall(r"(?:with|has|having)\s+([^,.;]+)", lowered)]
        marks += [m for m in re.findall(self.MARK_PATTERN, lowered) if not any(m in x for x in marks)]
        return list(dict.fromkeys(marks))

    def extract(self, text, image_bytes=None):
        lowered = text.lower()
        words = re.findall(r"[a-z]+", lowered)

        colours = self._find_colours(words)
        photo_colour = ""
        if image_bytes:
            try:
                photo_colour = self._image_colour(image_bytes)
            except Exception:
                photo_colour = ""
        if photo_colour and photo_colour not in colours:
            colours.append(photo_colour)

        category = self._find_category(lowered, set(words))
        brand = next((b.capitalize() for b in self.BRANDS if b in words), "")
        model_match = self.MODEL_PATTERN.search(text)
        model = model_match.group(0).title() if model_match else ""
        marks = self._find_marks(lowered)

        return {
            "category": category,
            "colour": ", ".join(colours),
            "brand": brand,
            "model": model,
            "marks": "; ".join(marks),
            "image_colour": photo_colour,
            "found": sum(bool(v) for v in (category != "Other", colours, brand, model, marks)),
        }

    # ---------- actions ----------

    def index(self):
        return render_template("attribute_extraction.html", extracted=None, text="",
                               saved=SampleData.get_state("saved_attributes", []))

    def analyse(self):
        text = request.form.get("description", "").strip()
        photo = request.files.get("photo")

        if not text and not (photo and photo.filename):
            flash("Enter a description or upload a photo.", "error")
            return redirect(url_for("attributes.index"))

        data = photo.read() if photo and photo.filename and photo.mimetype in ("image/jpeg", "image/png") else None
        return render_template("attribute_extraction.html", extracted=self.extract(text, data), text=text,
                               saved=SampleData.get_state("saved_attributes", []))

    def confirm(self):
        """The user confirms or edits the extracted attributes before saving."""
        record = {key: request.form.get(key, "").strip()
                  for key in ("category", "colour", "brand", "model", "marks")}

        # TODO (Sunday): save the confirmed attributes against the report in MySQL
        saved = list(SampleData.get_state("saved_attributes", []))
        saved.insert(0, record)
        SampleData.set_state("saved_attributes", saved[:10])

        flash("Attributes confirmed and saved.")
        return redirect(url_for("attributes.index"))
