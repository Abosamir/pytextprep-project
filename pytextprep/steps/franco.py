"""Franco Arabic transliteration, both directions.

Franco (also called Arabizi) is Arabic written in Latin letters with digits
standing in for the letters that have no Latin equivalent: 3 is ain, 7 is haa,
5 is khaa. It is how most Egyptians write Arabic on a phone, so any pipeline
built on social media text meets it immediately.

The two directions are not equally hard.

Arabic to franco is close to deterministic. One Arabic letter maps to one or
two Latin characters, so a character map over the string is enough.

Franco to Arabic is ambiguous, for three reasons. Franco writes the short
vowels that Arabic leaves out, so something has to be deleted and which
vowels is lexical rather than rule based. Digraphs collide, since the "sh" in
"mashy" is one letter but the s and h in "is-haq" are two. And conventions
disagree by region, so 9 is a saad to one writer and a qaaf to another.

So this module works in two layers. A shipped lexicon of common franco
spellings is tried first, which is correct by construction because a human
wrote each answer. Anything the lexicon does not know falls back to a
character by character transliteration, which is a reasonable guess rather
than a correct answer.

This is not the same thing as the slang normaliser. That substitutes whole
words inside one script. This converts between two scripts at character level,
and its failure mode is a misspelling rather than a missed word.
"""

from importlib.resources import files

from .cleaning import normalize_whitespace, require_str
from .tokenizer import word_tokenize
from ..registry import register_step

RESOURCES = "pytextprep.resources"
VOWELS = frozenset("aeiou")
ARTICLE = "ال"
ARTICLE_PREFIXES = ("el", "al", "il")


def _load_table(filename: str) -> dict[str, str]:
    """Load a two column TSV into a dict, skipping comments and blank lines.

    Args:
        filename: a file inside the package resources folder.

    Returns:
        A mapping from the first column to the second. A missing second
        column becomes an empty string, which deletes the key.
    """
    text = files(RESOURCES).joinpath(filename).read_text(encoding="utf-8")
    table = {}
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        table[parts[0]] = parts[1] if len(parts) > 1 else ""
    return table


FRANCO_TO_AR = _load_table("franco_to_ar.tsv")
AR_TO_FRANCO = _load_table("ar_to_franco.tsv")
FRANCO_WORDS = _load_table("franco_words.tsv")

_LONGEST_FRANCO_KEY = max(len(key) for key in FRANCO_TO_AR)
_LONGEST_AR_KEY = max(len(key) for key in AR_TO_FRANCO)


def _map_longest_first(text: str, table: dict[str, str], longest: int,
                        drop_short_vowels: bool = False) -> str:
    """Walk the text replacing the longest matching key at each position.

    Longest match first is what keeps a digraph from being read as two single
    letters.

    Args:
        text: the text to convert.
        table: the character mapping to apply.
        longest: the length of the longest key in the table.
        drop_short_vowels: skip a single vowel in the middle of the word,
            because Arabic does not write short vowels. A first or last vowel
            is kept, since those are long or need a carrier letter.

    Returns:
        The converted text. A character the table does not know is kept.
    """
    out = []
    position = 0
    while position < len(text):
        for size in range(min(longest, len(text) - position), 0, -1):
            chunk = text[position:position + size]
            if chunk in table:
                interior = 0 < position and position + size < len(text)
                skip = (drop_short_vowels and size == 1
                        and chunk in VOWELS and interior)
                if not skip:
                    out.append(table[chunk])
                position += size
                break
        else:
            out.append(text[position])
            position += 1
    return "".join(out)


def _franco_word_to_arabic(word: str, lexicon: dict[str, str],
                        table: dict[str, str], vowels: str) -> str:
    """Convert one franco word, lexicon first and transliteration second."""
    word = word.lower()

    known = lexicon.get(word)
    if known is not None:
        return known

    # "elshoghl" is the definite article glued to a word the lexicon knows
    for prefix in ARTICLE_PREFIXES:
        if word.startswith(prefix) and len(word) > len(prefix):
            stem = lexicon.get(word[len(prefix):])
            if stem is not None:
                return ARTICLE + stem

    return _map_longest_first(word, table, _LONGEST_FRANCO_KEY,
                            drop_short_vowels=(vowels == "short"))


def _join_articles(words: list[str]) -> list[str]:
    """Glue a standalone definite article onto the word after it.

    Franco is written both ways, "elshoghl" and "el shoghl", but Arabic only
    writes it joined.
    """
    joined = []
    for word in words:
        if joined and joined[-1] == ARTICLE:
            joined[-1] = ARTICLE + word
        else:
            joined.append(word)
    return joined


@register_step("franco_to_arabic")
@require_str
def franco_to_arabic(text: str, lexicon: dict[str, str] | None = None,
                     table: dict[str, str] | None = None,
                     vowels: str = "short") -> str:
    """Convert franco Arabic into Arabic script.

    Each word is looked up in the lexicon first. Words the lexicon does not
    know are transliterated character by character, which is a guess.

    This step must run before remove_digits or remove_punctuation, because in
    franco the digits are letters.

    Args:
        text: franco text, e.g. "ezzayak ya 3am".
        lexicon: franco spelling to Arabic word. Defaults to the shipped one.
        table: franco character to Arabic character. Defaults to the shipped one.
        vowels: "short" leaves an interior single vowel unwritten, which
            matches Arabic orthography. "long" writes every vowel.

    Returns:
        The Arabic text, words joined by single spaces.

    Raises:
        TypeError: if text is not a str.
        ValueError: if vowels is not "short" or "long".

    Example:
        >>> franco_to_arabic("ezzayak ya 3am")
        'إزيك يا عم'
    """
    if vowels not in ("short", "long"):
        raise ValueError(f"vowels must be 'short' or 'long', got {vowels!r}")

    words = lexicon if lexicon is not None else FRANCO_WORDS
    chars = table if table is not None else FRANCO_TO_AR

    converted = [_franco_word_to_arabic(word, words, chars, vowels)
                for word in word_tokenize(text)]
    return normalize_whitespace(" ".join(_join_articles(converted)))


@register_step("arabic_to_franco")
@require_str
def arabic_to_franco(text: str, table: dict[str, str] | None = None) -> str:
    """Convert Arabic script into franco.

    This direction needs no lexicon. One Arabic letter has one franco
    spelling, so a character map is enough. Information is lost, since saad
    and seen both become s.

    Args:
        text: Arabic text.
        table: Arabic character to franco. Defaults to the shipped one.

    Returns:
        The franco text, with spacing and any Latin characters left as they are.

    Raises:
        TypeError: if text is not a str.

    Example:
        >>> arabic_to_franco("ازيك يا عم")
        'azyk ya 3m'
    """
    chars = table if table is not None else AR_TO_FRANCO
    return _map_longest_first(text, chars, _LONGEST_AR_KEY)
