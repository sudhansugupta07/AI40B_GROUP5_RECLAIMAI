import re
from difflib import SequenceMatcher
from flask import current_app
from app.controllers import external_api
from app.models.support_models import SynonymModel


class SemanticMatcher:
    """Meaning-based description matching (story 11). Two descriptions score as related when their words mean
    the same thing ("bag" and "backpack"). It is always MIXED with plain keyword matching, never a replacement.
    Word groups are built in; extra synonyms come from the free Datamuse API and are saved in synonym_cache."""

    GROUPS = [
        {"bag", "backpack", "rucksack", "knapsack", "satchel", "handbag", "schoolbag", "daypack", "pack", "tote"},
        {"phone", "mobile", "cellphone", "smartphone", "handset", "iphone", "android"},
        {"laptop", "notebook", "macbook", "chromebook", "computer"},
        {"wallet", "purse", "billfold", "cardholder"},
        {"key", "keys", "keychain", "keyring", "fob"},
        {"watch", "wristwatch", "smartwatch"},
        {"headphones", "earphones", "earbuds", "headset", "airpods"},
        {"glasses", "spectacles", "eyeglasses", "sunglasses", "shades"},
        {"jacket", "coat", "hoodie", "sweater", "jumper"},
        {"charger", "adapter", "adaptor", "cable"},
        {"passport", "identity", "license", "licence", "citizenship", "document", "documents"},
        {"bottle", "flask", "tumbler", "thermos"},
        {"tablet", "ipad"}, {"camera", "dslr"}, {"umbrella", "brolly"},
        {"black", "dark"}, {"blue", "navy"}, {"silver", "grey", "gray"}, {"red", "maroon", "crimson"},
    ]
    STOP = {"the", "and", "with", "for", "was", "has", "have", "this", "that", "from", "near", "inside", "small",
            "large", "big", "item", "found", "lost", "very", "some", "there", "its", "his", "her", "our", "are"}
    MAX_LOOKUPS = 6

    def __init__(self):
        self.cached = SynonymModel.all_words()
        self.group_of = {}
        for index, group in enumerate(self.GROUPS):
            for word in group:
                self.group_of.setdefault(word, index)

    # ---------- words ----------

    @classmethod
    def tokens(cls, text):
        return [w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) >= 3 and w not in cls.STOP]

    @staticmethod
    def is_english(text):
        """Mixed or non-English text is compared by exact words only (it must degrade, never fail)."""
        letters = [c for c in (text or "") if c.isalpha()]
        return not letters or sum(1 for c in letters if c.isascii()) / len(letters) >= 0.7

    @staticmethod
    def _stem(word):
        return word[:-1] if len(word) > 3 and word.endswith("s") else word

    def related(self, a, b):
        if a == b or self._stem(a) == self._stem(b):
            return True
        if a in self.group_of and self.group_of.get(a) == self.group_of.get(b):
            return True
        return b in self.cached.get(a, ()) or a in self.cached.get(b, ())

    # ---------- scoring ----------

    def analyse(self, first, second):
        """Returns score 0-1, the related word pairs found, and whether the comparison was degraded."""
        if not (self.is_english(first) and self.is_english(second)):
            return {"score": None, "pairs": [], "degraded": True}
        a, b = sorted(set(self.tokens(first))), sorted(set(self.tokens(second)))
        if not a or not b:
            return {"score": 0.0, "pairs": [], "degraded": False}
        pairs = [(x, y) for x in a for y in b if self.related(x, y)]
        matched_a, matched_b = {x for x, _ in pairs}, {y for _, y in pairs}
        score = (len(matched_a) / len(a) + len(matched_b) / len(b)) / 2
        return {"score": score, "pairs": [(x, y) for x, y in pairs if x != y and self._stem(x) != self._stem(y)][:3],
                "degraded": False}

    @classmethod
    def keyword_score(cls, first, second):
        """Plain keyword matching: shared words and text similarity."""
        a, b = set(cls.tokens(first)), set(cls.tokens(second))
        jaccard = len(a & b) / len(a | b) if a | b else 0.0
        return max(jaccard, SequenceMatcher(None, (first or "").lower(), (second or "").lower()).ratio())

    def description_score(self, first, second):
        """40% keywords + 60% meaning. Returns (combined 0-1, keyword 0-1, semantic 0-1 or None, related pairs, degraded)."""
        keyword = self.keyword_score(first, second)
        meaning = self.analyse(first, second)
        if meaning["degraded"]:
            return keyword, keyword, None, [], True
        return 0.4 * keyword + 0.6 * meaning["score"], keyword, meaning["score"], meaning["pairs"], False

    # ---------- free API: Datamuse ----------

    @classmethod
    def warm(cls, text):
        """Look up words we do not know yet (called once when a report is saved; scoring itself never waits on the web)."""
        matcher = cls()
        if not cls.is_english(text):
            return 0
        saved = 0
        url = current_app.config.get("DATAMUSE_URL", "https://api.datamuse.com/words")
        for word in sorted(set(cls.tokens(text))):
            if saved >= cls.MAX_LOOKUPS:
                break
            if word in matcher.group_of or word in matcher.cached or len(word) < 4:
                continue
            data = external_api.get_json(url, {"ml": word, "max": 8})
            if data is None:             # offline: stop trying for this report
                break
            SynonymModel.put(word, {item["word"].lower() for item in data if " " not in item.get("word", " ")})
            saved += 1
        return saved
