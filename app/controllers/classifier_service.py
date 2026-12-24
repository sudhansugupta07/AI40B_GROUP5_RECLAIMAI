import re


class CategoryClassifier:
    """Story 6: suggests a category from the description with a confidence score. The user can always override it.
    No match at all -> 'Other', flagged for manual review."""

    KEYWORDS = {
        "Bag / Backpack": {"bag", "backpack", "rucksack", "satchel", "handbag", "luggage", "suitcase", "tote", "pouch", "schoolbag"},
        "Electronics": {"phone", "mobile", "smartphone", "iphone", "samsung", "laptop", "macbook", "tablet", "ipad", "charger",
                        "earphones", "headphones", "airpods", "earbuds", "camera", "smartwatch", "powerbank", "usb", "pendrive",
                        "calculator", "mouse", "keyboard", "dell", "lenovo", "xiaomi", "redmi", "oneplus", "oppo", "vivo"},
        "Wallet / Cards": {"wallet", "purse", "card", "cards", "debit", "credit", "atm", "cardholder", "cash", "money"},
        "Keys": {"key", "keys", "keychain", "keyring", "fob"},
        "Clothing": {"jacket", "coat", "hoodie", "sweater", "shirt", "tshirt", "cap", "hat", "scarf", "gloves", "shoes", "shoe",
                     "jeans", "uniform", "umbrella", "glasses", "sunglasses"},
        "Documents": {"passport", "license", "licence", "citizenship", "certificate", "document", "documents", "book", "books",
                      "notebook", "folder", "marksheet", "transcript", "id"},
    }
    NEEDS_REVIEW_BELOW = 40

    @classmethod
    def _scores(cls, text):
        words = re.findall(r"[a-z0-9]+", (text or "").lower())
        return {category: sum(1 for w in words if w in keys) for category, keys in cls.KEYWORDS.items()}

    @staticmethod
    def _confidence(top, second):
        return 0 if top == 0 else min(95, round(100 * top / (top + second + 0.5)))

    @classmethod
    def suggest(cls, text):
        scores = cls._scores(text)
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        top_category, top = ranked[0]
        second = ranked[1][1]
        if top == 0:
            return {"category": "Other", "confidence": 0, "needs_review": True, "alternatives": []}
        confidence = cls._confidence(top, second)
        return {"category": top_category, "confidence": confidence, "needs_review": confidence < cls.NEEDS_REVIEW_BELOW,
                "alternatives": [c for c, n in ranked[1:3] if n > 0]}

    @classmethod
    def confidence_for(cls, text, chosen):
        """How sure the classifier is about the category the user actually chose."""
        scores = cls._scores(text)
        if chosen == "Other":
            return 0
        mine = scores.get(chosen, 0)
        others = max([n for c, n in scores.items() if c != chosen] or [0])
        return cls._confidence(mine, others)
