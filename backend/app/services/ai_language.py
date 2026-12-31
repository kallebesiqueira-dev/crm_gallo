"""What every AI answer has in common: the reader's language and plain text."""

import re

LANGUAGES = {
    "en": "English",
    "pt": "Brazilian Portuguese",
    "it": "Italian",
    "es": "Spanish",
    "fr": "French",
    "de": "German (Swiss spelling, ss instead of ß)",
    "rm": "Romansh (Rumantsch Grischun)",
}


def language(locale: str | None) -> str:
    return LANGUAGES.get((locale or "en")[:2], LANGUAGES["en"])


def house_style(locale: str | None) -> str:
    """Goes last in the system prompt, where models weigh it most."""
    name = language(locale)
    return (
        f"\n\nLANGUAGE: write the whole answer in {name}. The page is in {name}, and these "
        "instructions being in English changes nothing. Only if the person's latest message is "
        "clearly written in another language, use that one.\n"
        "FORM: plain text, as in a chat message. No Markdown: no asterisks, hashes, backticks, "
        "tables or bold. No emoji. Start with the answer itself. Use short sentences. When there "
        "are three or more items, put each on its own line starting with '- '."
    )


_RULES = [
    (re.compile(r"```\w*\n?|`"), ""),
    (re.compile(r"^\s{0,3}#{1,6}\s+", re.M), ""),
    (re.compile(r"^\s*(?:[-*_]\s*){3,}$", re.M), ""),
    (re.compile(r"^(\s*)[*•+]\s+", re.M), r"\1- "),
    (re.compile(r"\*\*|__"), ""),
    (re.compile(r"(?<!\w)[*_](\S(?:[^*_\n]*\S)?)[*_](?!\w)"), r"\1"),
    (re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)"), r"\1 (\2)"),
    (re.compile(r"\n{3,}"), "\n\n"),
]


def plain(text: str) -> str:
    """Remove the Markdown a model writes even when asked not to."""
    for pattern, replacement in _RULES:
        text = pattern.sub(replacement, text)
    return text.strip()
