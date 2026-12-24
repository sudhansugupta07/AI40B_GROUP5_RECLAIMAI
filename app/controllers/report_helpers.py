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
    def enrich(cls, kind, report_id, location, description, category):
        """After a report is saved: coordinates (OpenStreetMap), colour and brand, the AI category confidence and the
        word meanings (Datamuse). Every step is optional - a failure here never stops the report from being saved."""
        from app.controllers.attribute_extraction_controller import AttributeExtractionController
        from app.controllers.classifier_service import CategoryClassifier
        from app.controllers.geocode_service import GeocodeService
        from app.controllers.semantic_service import SemanticMatcher
        from app.database import Database
        table = GeocodeService.TABLES[kind]
        try:
            GeocodeService.locate_report(kind, report_id, location)
        except Exception:
            pass
        try:
            extracted = AttributeExtractionController().extract(description)
            known = set(AttributeExtractionController.COLOURS) | set(AttributeExtractionController.COLOUR_ALIASES)
            colour = next((w for w in description.lower().replace(",", " ").split() if w in known), "")
            confidence = CategoryClassifier.confidence_for(description, category)
            Database.execute(f"UPDATE `{table}` SET colour = %s, brand = %s, category_confidence = %s, needs_review = %s WHERE id = %s",
                             (colour or None, extracted["brand"] or None, confidence, 1 if category == "Other" else 0, report_id))
        except Exception:
            pass
        try:
            SemanticMatcher.warm(description)
        except Exception:
            pass

    @classmethod
    def backfill_offline(cls):
        """Colour, brand, category confidence and map position for reports saved before these existed (no internet needed)."""
        from app.controllers.attribute_extraction_controller import AttributeExtractionController
        from app.controllers.classifier_service import CategoryClassifier
        from app.controllers.geocode_service import GeocodeService
        from app.database import Database
        GeocodeService.fill_missing(limit=100000, network=False)
        known = set(AttributeExtractionController.COLOURS) | set(AttributeExtractionController.COLOUR_ALIASES)
        for kind, table in GeocodeService.TABLES.items():
            for row in Database.fetch_all(f"SELECT id, description, category FROM `{table}` WHERE category_confidence IS NULL"):
                extracted = AttributeExtractionController().extract(row["description"])
                colour = next((w for w in row["description"].lower().replace(",", " ").split() if w in known), "")
                Database.execute(f"UPDATE `{table}` SET colour = %s, brand = %s, category_confidence = %s, needs_review = %s WHERE id = %s",
                                 (colour or None, extracted["brand"] or None,
                                  CategoryClassifier.confidence_for(row["description"], row["category"]),
                                  1 if row["category"] == "Other" else 0, row["id"]))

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