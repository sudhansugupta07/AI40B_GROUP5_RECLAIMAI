import io, re
from flask import render_template, request, flash, redirect, url_for
from app.controllers.sample_data import get_state, set_state

try:
    from PIL import Image
except ImportError:
    Image = None

COLOURS = {"black": (20, 20, 20), "white": (240, 240, 240), "red": (200, 30, 30), "blue": (30, 60, 200),
           "green": (30, 150, 60), "yellow": (240, 210, 40), "grey": (128, 128, 128), "brown": (110, 70, 40),
           "pink": (240, 130, 180), "purple": (130, 50, 160), "orange": (240, 130, 30)}
COLOUR_ALIASES = {"gray": "grey", "silver": "grey", "golden": "yellow", "gold": "yellow"}
BRANDS = ["samsung", "apple", "iphone", "xiaomi", "redmi", "oneplus", "oppo", "vivo", "realme", "dell", "hp", "lenovo", "asus",
          "acer", "sony", "nike", "adidas", "puma", "wildcraft", "casio", "fossil", "jbl", "boat"]
CATEGORIES = {"Phone": ["phone", "mobile", "iphone", "smartphone", "galaxy", "redmi"], "Laptop": ["laptop", "macbook", "notebook", "thinkpad"],
              "Bag": ["bag", "backpack", "rucksack", "handbag", "purse"], "Wallet": ["wallet", "cardholder"],
              "Documents": ["passport", "citizenship", "licence", "license", "document", "id card", "certificate"],
              "Keys": ["key", "keys", "keychain", "keyring"], "Watch": ["watch", "smartwatch"], "Earphones": ["earphone", "earbuds", "airpods", "headphone"]}
MODEL_RE = re.compile(r"\b(galaxy\s?[a-z]?\d{1,3}\w*|iphone\s?\d{1,2}\s?(?:pro max|pro|plus|mini)?|redmi\s?(?:note\s?)?\d+\w*|"
                      r"macbook\s?(?:air|pro)?|thinkpad\s?\w*|airpods\s?(?:pro|max)?)\b", re.I)
MARK_WORDS = r"(scratch(?:es|ed)?|crack(?:ed)?|sticker|dent(?:ed)?|engraved|initials?|keychain|torn|stain(?:ed)?|broken|name tag)"


def _image_colour(data):
    if Image is None:
        return None
    img = Image.open(io.BytesIO(data)).convert("RGB").resize((32, 32))
    px = list(img.getdata())
    avg = tuple(sum(c[i] for c in px) // len(px) for i in range(3))
    return min(COLOURS, key=lambda n: sum((a - b) ** 2 for a, b in zip(avg, COLOURS[n])))


def extract(text, image_bytes=None):
    low = text.lower()
    words = set(re.findall(r"[a-z]+", low))
    colours = []
    for w in re.findall(r"[a-z]+", low):
        w = COLOUR_ALIASES.get(w, w)
        if w in COLOURS and w not in colours:
            colours.append(w)
    from_image = None
    if image_bytes:
        try:
            from_image = _image_colour(image_bytes)
        except Exception:
            from_image = None
    if from_image and from_image not in colours:
        colours.append(from_image)
    category = next((c for c, kws in CATEGORIES.items() if any((k in words) or (" " in k and k in low) for k in kws)), "Other")
    brand = next((b.capitalize() for b in BRANDS if b in words), "")
    model = (MODEL_RE.search(text).group(0).title() if MODEL_RE.search(text) else "")
    marks = [m.strip() for m in re.findall(r"(?:with|has|having)\s+([^,.;]+)", low)]
    marks += [m for m in re.findall(MARK_WORDS, low) if not any(m in x for x in marks)]
    return {"category": category, "colour": ", ".join(colours), "brand": brand, "model": model,
            "marks": "; ".join(dict.fromkeys(marks)), "image_colour": from_image or "",
            "found": sum(bool(v) for v in (category != "Other", colours, brand, model, marks))}


def index():
    return render_template("attribute_extraction.html", extracted=None, text="", saved=get_state("saved_attributes", []))


def analyse():
    text = request.form.get("description", "").strip()
    if not text and not request.files.get("photo"):
        flash("Enter a description or upload a photo.", "error")
        return redirect(url_for("attributes.index"))
    photo = request.files.get("photo")
    data = photo.read() if photo and photo.filename and photo.mimetype in ("image/jpeg", "image/png") else None
    return render_template("attribute_extraction.html", extracted=extract(text, data), text=text,
                           saved=get_state("saved_attributes", []))


def confirm():
    """User confirms/edits extracted attributes before saving (session demo only; MySQL later)."""
    record = {k: request.form.get(k, "").strip() for k in ("category", "colour", "brand", "model", "marks")}
    saved = list(get_state("saved_attributes", []))
    saved.insert(0, record)
    set_state("saved_attributes", saved[:10])
    flash("Attributes confirmed and saved.")
    return redirect(url_for("attributes.index"))
