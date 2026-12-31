"""Sample texts in the language of the page."""

from app.demo.texts import de, en, es, fr, it, pt
from app.demo.texts.base import Texts

__all__ = ["Texts", "texts_for"]

_BY_LOCALE = {
    "en": en.TEXTS,
    "it": it.TEXTS,
    "pt": pt.TEXTS,
    "es": es.TEXTS,
    "fr": fr.TEXTS,
    "de": de.TEXTS,
    # No Romansh sample data: German is the closest one its readers share.
    "rm": de.TEXTS,
}


def texts_for(locale: str) -> Texts:
    return _BY_LOCALE.get(locale, en.TEXTS)
