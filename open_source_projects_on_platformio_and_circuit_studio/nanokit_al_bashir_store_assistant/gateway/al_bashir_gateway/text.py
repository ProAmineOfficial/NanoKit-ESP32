# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Comparing what a customer typed with the names in the shop's list, in Arabic, French and English.

Two texts are compared after both were brought to one plain form: no accents, no Arabic short vowels, one shape
for the letters that are written in several ways, digits in one script. Nothing here guesses a meaning.
"""
from __future__ import annotations

import re
import unicodedata

LANGS = ("ar-DZ", "ar", "fr", "en")

_ARABIC_SHAPES = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ة": "ه", "ى": "ي", "ؤ": "و", "ئ": "ي", "ـ": "",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
    "’": " ", "'": " ", "ʼ": " ",
})
_MARKS = re.compile(r"[\u0300-\u036f\u064b-\u065f\u0670]")
_NOT_WORD = re.compile(r"[^0-9a-z\u0621-\u064a]+")


def normalise(text: str) -> str:
    """The plain form of a text: lower case, no marks, words separated by single spaces."""
    text = unicodedata.normalize("NFKD", str(text)).lower()
    text = _MARKS.sub("", text).translate(_ARABIC_SHAPES)
    return _NOT_WORD.sub(" ", text).strip()


def words(text: str) -> list[str]:
    return normalise(text).split()


def language(code: str | None) -> str:
    """One of the four languages of the robot; anything else is Algerian Darija, the robot's first language."""
    return code if code in LANGS else LANGS[0]
