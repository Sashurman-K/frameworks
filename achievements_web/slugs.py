"""Автоматические ASCII-slug для названий на русском и латинице."""
from uuid import uuid4

from django.utils.text import slugify


RUSSIAN_LETTERS = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
LATIN_PARTS = (
    "a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l",
    "m", "n", "o", "p", "r", "s", "t", "u", "f", "kh", "ts", "ch", "sh",
    "shch", "", "y", "", "e", "yu", "ya",
)
TRANSLITERATION = str.maketrans(dict(zip(RUSSIAN_LETTERS, LATIN_PARTS)))


def make_achievement_slug(title):
    stem = slugify(title.casefold().translate(TRANSLITERATION))
    stem = stem[:147].strip("-") or "achievement"
    return f"{stem}-{uuid4().hex}"
