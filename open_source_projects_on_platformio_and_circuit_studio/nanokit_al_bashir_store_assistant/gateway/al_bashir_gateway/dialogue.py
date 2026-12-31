# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""What Al-Bashir answers, without any key and without any model.

Every answer is put together from two sources only: the sentences in resources/ (the reviewed ones first) and the
public view of the shop's list. A price or a shelf is copied from the list, never produced. The engine

  - answers the questions about its creator with the reviewed sentences, which no setting and no product can change;
  - never tells a quantity, a reorder level, a notice to the owner or anything about staff;
  - keeps what one customer asked apart from the next customer (one short memory per session);
  - returns text and a named intent. Nothing it returns is ever used as a command for the robot.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .text import LANGS, language, normalise, words

SESSION_SECONDS = 120          # a customer's short memory ends two minutes after their last question
MAX_QUESTION = 200
NAME_FIELD = {"ar-DZ": "name_ar", "ar": "name_ar", "fr": "name_fr", "en": "name_en"}
DINAR = {"ar-DZ": "دج", "ar": "دج"}

# Words that show what is asked. Each list is brought to the plain form of text.normalise() below, once, when the
# module is loaded, so a phrase can be written here the way people write it.
_GREETING = ("السلام عليكم", "سلام", "صباح الخير", "مساء الخير", "اهلا", "مرحبا", "bonjour", "bonsoir", "salut", "hello", "hi", "good morning", "good evening", "salam")
_THANKS = ("شكرا", "صحيت", "يعطيك الصحه", "بارك الله فيك", "merci", "thanks", "thank you", "مع السلامه", "بسلامه", "au revoir", "goodbye", "bye")
_QUANTITY = ("شحال بقى", "شحال بقات", "شحال باقي", "كم بقي", "كم تبقى", "كم قطعه", "كم عدد", "الكميه", "شحال من حبه", "combien en reste", "combien il en reste", "combien reste", "quelle quantite",
             "how many", "quantity", "how much stock", "in stock how")
_PRIVATE = ("سعر الشراء", "الربح", "المورد", "حد الطلب", "تنبيه", "الموظف", "العامل", "صاحب المحل", "المالك", "كلمه السر", "prix d achat", "marge", "fournisseur", "seuil", "employe", "proprietaire",
            "mot de passe", "cost price", "margin", "supplier", "reorder", "employee", "employees", "owner", "password", "alert", "alerts", "notices")
_LIST_ALL = ("كل المنتجات", "واش عندكم", "ماذا لديكم", "ما عندكم", "وش كاين", "واش كاين", "tous les produits", "qu avez vous", "que vendez vous", "all products", "all items", "what do you have", "what do you sell")
_BUDGET = ("اقل من", "تحت", "ما يفوتش", "لا يتجاوز", "moins de", "en dessous de", "pas plus de", "less than", "under", "below", "cheaper than", "at most")
_PRICE = ("بشحال", "شحال", "كم سعر", "كم ثمن", "السعر", "الثمن", "بكم", "combien", "quel prix", "le prix", "how much", "price", "cost")
_STAFF = ("البايع", "البائع", "موظف", "عيط", "نادي", "vendeur", "appeler", "staff", "someone", "human", "person")
_CREATOR = {   # topic -> any of these word groups
    "who-invented-you": ("اخترعك", "صنعك", "خلقك", "مخترعك", "صممك", "طورك", "دارك", "qui t a invente", "qui t a cree", "qui t a fabrique", "ton inventeur", "who invented you", "who made you",
                         "who created you", "who built you", "who designed you", "your inventor", "your creator"),
    "who-is-pro-amine": ("شكون هو برو امين", "من هو برو امين", "من هو امين", "شكون امين", "qui est pro amine", "qui est amine", "who is pro amine", "who is amine", "who s pro amine"),
    "what-does-he-develop": ("واش يدير امين", "ماذا يطور", "واش يطور", "ما الذي يطوره", "que developpe", "qu est ce qu il developpe", "il fait quoi", "what does he develop", "what does he do", "what does he make"),
    "an-example": ("عطيني مثال", "اعطني مثالا", "اعطني مثال", "مثال", "كيفاش تخدم", "كيف تعمل", "un exemple", "comment ca marche", "comment tu fonctionnes", "how does that work", "how do you work", "an example", "give me an example"),
    "other-projects": ("مشاريع اخرى", "ابرز مشاريعه", "مشاريعه", "ses autres projets", "autres projets", "ses projets", "what else has he worked on", "other projects", "his projects", "what else"),
}
_NUMBER = re.compile(r"\d{1,8}")


def _plain(phrases) -> tuple[str, ...]:
    return tuple(dict.fromkeys(normalise(p) for p in phrases))


_GREETING, _THANKS, _QUANTITY, _PRIVATE, _LIST_ALL, _BUDGET, _PRICE, _STAFF = (_plain(group) for group in (_GREETING, _THANKS, _QUANTITY, _PRIVATE, _LIST_ALL, _BUDGET, _PRICE, _STAFF))
_CREATOR = {topic: _plain(phrases) for topic, phrases in _CREATOR.items()}


class Resources:
    """The sentences of the robot, read once from the resources folder of the project."""

    def __init__(self, folder: Path | str):
        folder = Path(folder)
        self.profile = json.loads((folder / "reviewed" / "creator_profile.json").read_text(encoding="utf-8"))
        self.reviewed = json.loads((folder / "reviewed" / "robot_phrases.json").read_text(encoding="utf-8"))
        self.pending = json.loads((folder / "pending_review" / "phrases.json").read_text(encoding="utf-8"))
        self.owner_notices = {k: v for k, v in self.reviewed["owner_notice_templates_ar"].items() if not k.startswith("_")}
        # Each reviewed question, in its plain form, leads to its reviewed answer.
        self.exact: dict[str, tuple[str, str, str]] = {}
        self.answers: dict[tuple[str, str], str] = {}
        for lang in LANGS:
            for entry in self.profile["entries"][lang]:
                self.exact.setdefault(normalise(entry["question"]), (lang, entry["topic"], entry["answer"]))
                self.answers[(lang, entry["topic"])] = entry["answer"]

    def store(self, key: str, lang: str) -> str:
        if key in self.reviewed["store_templates"]:
            return self.reviewed["store_templates"][key][lang]
        if key in self.reviewed["store"]:
            return self.reviewed["store"][key][lang]
        return self.pending["store"][key][lang]

    def robot(self, key: str, lang: str) -> str:
        return self.pending["robot"][key][lang]


def _has(plain: str, phrases) -> bool:
    padded = f" {plain} "
    return any(f" {p} " in padded for p in phrases)


class Dialogue:
    def __init__(self, catalog, resources: Resources, stale_after_days: float = 14.0, clock=time.monotonic):
        self._catalog, self._res, self._stale, self._clock = catalog, resources, stale_after_days, clock
        self._sessions: dict[str, tuple[float, str]] = {}   # session -> (last use, sku last talked about)

    # ---------------------------------------------------------------------------------------- session memory
    def _remember(self, session: str, sku: str | None) -> None:
        now = self._clock()
        self._sessions = {k: v for k, v in self._sessions.items() if now - v[0] < SESSION_SECONDS}
        if session and sku:
            self._sessions[session] = (now, sku)

    def _recall(self, session: str) -> str | None:
        entry = self._sessions.get(session)
        return entry[1] if entry and self._clock() - entry[0] < SESSION_SECONDS else None

    def forget(self, session: str | None = None) -> None:
        """Called when a customer leaves: nothing of their questions stays."""
        if session is None:
            self._sessions.clear()
        else:
            self._sessions.pop(session, None)

    # ------------------------------------------------------------------------------------------------ helpers
    def is_stale(self) -> bool:
        age = self._catalog.age_days()
        return age is not None and age > self._stale

    def _price(self, item: dict, lang: str) -> str:
        return f"{item['price']} {DINAR.get(lang, item['currency']) if item['currency'] == 'DZD' else item['currency']}"

    def _name(self, item: dict, lang: str) -> str:
        return item[NAME_FIELD[lang]]

    def _public(self, item: dict, lang: str) -> dict:
        return {"sku": item["sku"], "name": self._name(item, lang), "price": item["price"], "currency": item["currency"], "shelf": item["shelf"], "available": item["available"]}

    def _answer(self, intent: str, lang: str, reply: str, items=(), source: str = "catalog") -> dict:
        if source == "catalog" and items and self.is_stale():
            reply = f"{reply} {self._res.store('stale-note', lang)}"
        return {"intent": intent, "lang": lang, "reply": reply, "items": [self._public(i, lang) for i in items], "source": source, "stale": self.is_stale()}

    def _match(self, plain: str, items: list[dict]) -> list[dict]:
        """Products whose name, in any language, or whose code shares the most words with the question."""
        asked = set(plain.split())
        scored = []
        for item in items:
            best = 0
            for field in ("name_ar", "name_fr", "name_en", "sku"):
                name = words(item[field])
                if not name:
                    continue
                common = len(asked.intersection(name))
                # Arabic nouns are often asked with the article: "السيارة" for "سيارة".
                common += sum(1 for w in name if w not in asked and ("ال" + w in asked or (w.startswith("ال") and w[2:] in asked)))
                if common == len(name) or (common and common >= max(1, len(name) - 1)):
                    best = max(best, common * 2 + (1 if common == len(name) else 0))
            if best:
                scored.append((best, item))
        if not scored:
            return []
        top = max(score for score, _ in scored)
        return [item for score, item in scored if score == top]

    def _product_reply(self, item: dict, lang: str, session: str, intent: str = "product") -> dict:
        self._remember(session, item["sku"])
        key = "available" if item["available"] else "unavailable"
        text = self._res.store(key, lang).format(name=self._name(item, lang), price=self._price(item, lang), shelf=item["shelf"])
        return self._answer(intent, lang, text, [item])

    # --------------------------------------------------------------------------------------------------- ask
    def ask(self, text: str, lang: str | None = None, session: str = "") -> dict:
        lang = language(lang)
        text = str(text or "")[:MAX_QUESTION]
        plain = normalise(text)
        if not plain:
            return self._answer("empty", lang, self._res.store("fallback", lang), source="phrase")

        # 1. The creator profile and the greeting: reviewed sentences, before anything a product could be named.
        if plain in self._res.exact:
            _, topic, _ = self._res.exact[plain]
            return self._answer("greeting" if topic == "greeting" else "creator", lang, self._res.answers[(lang, topic)], source="reviewed")
        for topic, phrases in _CREATOR.items():
            if _has(plain, phrases):
                return self._answer("creator", lang, self._res.answers[(lang, topic)], source="reviewed")

        # 2. What a customer is never told.
        if _has(plain, _QUANTITY):
            return self._answer("quantity-private", lang, self._res.store("quantity-private", lang), source="phrase")
        if _has(plain, _PRIVATE) or _has(plain, _STAFF):
            return self._answer("ask-staff", lang, self._res.robot("ask-staff", lang), source="phrase")

        items = self._catalog.public_items()

        # 3. A budget: only what is available, at or under the amount that was said.
        numbers = [int(n) for n in _NUMBER.findall(plain)]
        if numbers and _has(plain, _BUDGET):
            limit = max(numbers)
            fitting = [i for i in items if i["available"] and float(i["price"]) < limit]
            shown = f"{limit} {DINAR.get(lang, 'DZD')}" if all(i["currency"] == "DZD" for i in items) else str(limit)
            if not fitting:
                return self._answer("budget", lang, self._res.store("budget-none", lang).format(limit=shown), source="phrase")
            listed = "، ".join(self._name(i, lang) for i in fitting[:6]) if lang.startswith("ar") else ", ".join(self._name(i, lang) for i in fitting[:6])
            return self._answer("budget", lang, self._res.store("budget-list", lang).format(limit=shown, items=listed), fitting[:6])

        # 4. Everything the shop has.
        if _has(plain, _LIST_ALL):
            if not items:
                return self._answer("list", lang, self._res.store("list-empty", lang), source="phrase")
            listed = ("، " if lang.startswith("ar") else ", ").join(self._name(i, lang) for i in items[:8])
            return self._answer("list", lang, self._res.store("list-all", lang).format(items=listed), items[:8])

        # 5. A product by its name.
        found = self._match(plain, items)
        if len(found) == 1:
            return self._product_reply(found[0], lang, session)
        if len(found) > 1:
            listed = ("، " if lang.startswith("ar") else ", ").join(self._name(i, lang) for i in found[:4])
            return self._answer("several", lang, self._res.store("several-match", lang).format(items=listed), found[:4])

        # 6. "How much is it?" about the product this same customer just asked for.
        if _has(plain, _PRICE):
            last = self._recall(session)
            item = next((i for i in items if i["sku"] == last), None) if last else None
            if item is not None:
                if not item["available"]:
                    return self._product_reply(item, lang, session, "price")
                self._remember(session, item["sku"])
                return self._answer("price", lang, self._res.store("price-of", lang).format(name=self._name(item, lang), price=self._price(item, lang)), [item])

        if _has(plain, _GREETING):
            return self._answer("greeting", lang, self._res.answers[(lang, "greeting")], source="reviewed")
        if _has(plain, _THANKS):
            return self._answer("thanks", lang, self._res.store("thanks", lang), source="phrase")
        # 7. Nothing recognised: a word that could be a product name gets "no such product", anything else the offer of help.
        if len(plain.split()) <= 3 and items:
            return self._answer("no-match", lang, self._res.store("no-match", lang), source="reviewed")
        return self._answer("unknown", lang, self._res.store("fallback", lang), source="phrase")
