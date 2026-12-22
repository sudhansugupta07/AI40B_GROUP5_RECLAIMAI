import re
from datetime import datetime
from flask import current_app
from app.controllers.upload_controller import UploadController


class ReportHelpers:
    """Shared by the lost and found report forms."""

    CATEGORIES = ["Bag / Backpack", "Electronics", "Wallet / Cards", "Keys", "Clothing", "Documents", "Other"]
    FORM_TIME = "%Y-%m-%dT%H:%M"
    MARK_WORDS = re.compile(r"sticker|scratch|engrav|serial|dent|torn|stain|initials|imei", re.I)

    @classmethod
    def parse_datetime(cls, value):
        try:
            return datetime.strptime(value, cls.FORM_TIME)
        except (ValueError, TypeError):
            return None

    @classmethod
    def save_private_attributes(cls, lost_report_id, description, marks):
        """Colour (as written), brand, model and marks of a lost item: kept private for verification questions."""
        from app.controllers.attribute_extraction_controller import AttributeExtractionController
        from app.models.attribute_model import LostAttributeModel
        extracted = AttributeExtractionController().extract(description)
        known = set(AttributeExtractionController.COLOURS) | set(AttributeExtractionController.COLOUR_ALIASES)
        written = next((w for w in description.lower().replace(",", " ").split() if w in known), "")
        LostAttributeModel.save_many(lost_report_id, {"unique_marks": marks, "colour": written,
                                                      "brand": extracted["brand"], "model": extracted["model"]})

    @classmethod
    def save_images(cls, files):
        """Compress and store the uploaded photos (JPEG/PNG, max N). Returns the saved file names."""
        uploader = UploadController()
        limit = current_app.config.get("MAX_IMAGES_PER_REPORT", 5)
        saved = []
        for file in files:
            if len(saved) >= limit:
                break
            record = uploader._save_compressed(file)
            if record:
                saved.append(record["file"])
        return saved
