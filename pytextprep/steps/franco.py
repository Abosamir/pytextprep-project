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

So franco to Arabic works in layers, most trusted first.

1. A shipped lexicon of common franco spellings, correct by construction
   because a human wrote each answer. "elshoghl", the article glued to a
   known word, counts as a hit too.
2. Stretched words. Franco stretches a letter for emphasis, "hamooooot" or
   "bthazeeeeeery". A run of three or more of one letter is shrunk back to
   one or two copies and each version is looked up again.
3. Spelling correction. A word that is still unknown is compared with every
   lexicon spelling using an edit distance that knows franco, so swapping a
   vowel or writing h for 7 costs little and adding a consonant costs a lot.
   A close enough, unambiguous match is used. suggest_franco exposes the
   same search as a "did you mean" list.
4. Character by character transliteration, a reasonable guess rather than
   a correct answer.

Arabic to franco uses a word list too, so a known word comes out the way
people write it, "ezzayak" rather than "azyk", and only an unknown word falls
back to the character map.

This is not the same thing as the slang normaliser. That substitutes whole
words inside one script. This converts between two scripts at character level,
and its failure mode is a misspelling rather than a missed word.
"""

import re
from functools import lru_cache
from importlib.resources import files
from itertools import groupby, product

from .arabic import normalize_arabic
from .cleaning import normalize_whitespace, require_str
from .tokenizer import word_tokenize
from ..registry import register_step

RESOURCES = "pytextprep.resources"
VOWELS = frozenset("aeiou")
ARTICLE = "ال"
ARTICLE_PREFIXES = ("el", "al", "il")
LAUGH = "ههههه"

# "haha", "hahaha", "hhhhh", "ahahah": laughter, not a word to transliterate
_LAUGHTER = re.compile(r"(?:ha|ah|h){2,}a?")
# one Arabic word, tashkeel and tatweel included so they are cleaned with it
_ARABIC_WORD = re.compile(r"[\u0621-\u063A\u0640-\u0652\u0670]+")
_TASHKEEL = re.compile(r"[\u0640\u064B-\u0652\u0670]")

# a letter written three or more times in a row is a stretched letter
_STRETCH_RUN = 3
# past this many stretched runs in one word the variants are not worth trying
_MAX_STRETCHED_RUNS = 5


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
ARABIC_WORDS = _load_table("arabic_words.tsv")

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


# --------------------------------------------------------------------------
# Stretched letters: "hamooooot", "bthazeeeeeery", "7elwwwww"
# --------------------------------------------------------------------------

def _unstretch(word: str, vowels: frozenset = VOWELS) -> list[str]:
    """Return the ways a stretched word could have been spelled, best first.

    Every run of three or more of one letter becomes either one or two
    copies. A stretched vowel tries two copies first, because people stretch
    the long vowel of the word ("hamooot" is "hamoot"). A stretched consonant
    tries one copy first ("7elwwww" is "7elw").

    Args:
        word: one lowercase word.
        vowels: the letters that count as vowels.

    Returns:
        The spellings to try, best guess first. Empty if nothing is stretched.

    Example:
        >>> _unstretch("hamoooot")
        ['hamoot', 'hamot']
    """
    runs = [(letter, len(list(group))) for letter, group in groupby(word)]
    stretched = sum(count >= _STRETCH_RUN for _, count in runs)
    if not stretched or stretched > _MAX_STRETCHED_RUNS:
        return []

    choices = []
    for letter, count in runs:
        if count < _STRETCH_RUN:
            choices.append([letter * count])
        elif letter in vowels:
            choices.append([letter * 2, letter])
        else:
            choices.append([letter, letter * 2])
    return ["".join(parts) for parts in product(*choices)]


# --------------------------------------------------------------------------
# Spelling correction: "did you mean"
# --------------------------------------------------------------------------

# Letters that franco writers swap for each other, with the cost of the swap.
# Anything not listed costs a full 1.0.
_CHEAP_SWAPS = {
    **{frozenset(pair): 0.3 for pair in
        ("ae", "ai", "ao", "au", "ei", "eo", "eu", "io", "iu", "ou",
        "iy", "ey", "ow", "uw", "7h", "2q", "8q", "6t", "9s", "gj", "ck")},
    **{frozenset(pair): 0.5 for pair in
        ("2a", "2e", "2o", "3a", "3e", "5k", "kq", "8g", "6d", "dz")},
}
_DIGRAPH_FIRST = frozenset("skgtdc")
_EDGE_CONSONANT_COST = 2.0


def _gap_cost(word: str, position: int) -> float:
    """Cost of a letter in word that the other spelling does not have.

    Missing a vowel, a doubled letter, a hamza or the h of a digraph is a
    spelling difference and is cheap. Missing a consonant at the start or end
    of the word is usually a different word (a verb prefix, a suffix), so it
    is made expensive enough that correction never crosses it.
    """
    letter = word[position]
    before = word[position - 1] if position > 0 else ""
    after = word[position + 1] if position + 1 < len(word) else ""
    if letter in (before, after):
        return 0.2
    if letter in VOWELS or letter == "'":
        return 0.4
    if letter == "h" and (before in _DIGRAPH_FIRST or
                        (not after and before in VOWELS)):
        return 0.4
    if letter == "2":
        return 0.4
    if letter in "3y":
        return 0.6
    if position == 0 or position == len(word) - 1:
        return _EDGE_CONSONANT_COST
    return 1.0


def _franco_distance(first: str, second: str) -> float:
    """Weighted edit distance between two franco spellings.

    It is the usual insert, delete, substitute and swap-neighbours distance,
    with costs taken from how franco writers actually disagree.

    Example:
        >>> _franco_distance("shokrn", "shokran")
        0.4
    """
    rows, cols = len(first) + 1, len(second) + 1
    table = [[0.0] * cols for _ in range(rows)]
    for i in range(1, rows):
        table[i][0] = table[i - 1][0] + _gap_cost(first, i - 1)
    for j in range(1, cols):
        table[0][j] = table[0][j - 1] + _gap_cost(second, j - 1)

    for i in range(1, rows):
        for j in range(1, cols):
            a, b = first[i - 1], second[j - 1]
            swap = 0.0 if a == b else _CHEAP_SWAPS.get(frozenset((a, b)), 1.0)
            best = min(table[i - 1][j] + _gap_cost(first, i - 1),
                    table[i][j - 1] + _gap_cost(second, j - 1),
                    table[i - 1][j - 1] + swap)
            if (i > 1 and j > 1 and a == second[j - 2]
                    and first[i - 2] == b and a != b):
                best = min(best, table[i - 2][j - 2] + 0.6)
            table[i][j] = best
    return round(table[-1][-1], 2)


def _max_distance(word: str) -> float:
    """How far a spelling may be from a lexicon word and still be corrected.

    Short words are left alone, because at three letters almost every word is
    one edit away from another real word.
    """
    if len(word) <= 3:
        return 0.0
    if len(word) == 4:
        return 0.8
    return 1.2


def _ranked_matches(word: str, lexicon: dict[str, str],
                    limit: float) -> list[tuple[float, str, str]]:
    """Every lexicon spelling within limit of word, closest first.

    Returns:
        (distance, franco spelling, Arabic) triples, one per Arabic word,
        keeping that word's closest spelling.
    """
    best: dict[str, tuple[float, str, str]] = {}
    for key, arabic in lexicon.items():
        if abs(len(key) - len(word)) > 3:
            continue
        distance = _franco_distance(word, key)
        if distance > limit:
            continue
        candidate = (distance, key, arabic)
        if arabic not in best or candidate < best[arabic]:
            best[arabic] = candidate
    return sorted(best.values())


@lru_cache(maxsize=4096)
def _default_correction(word: str) -> str | None:
    """_correct against the shipped lexicon, cached since it never changes."""
    return _correct_uncached(word, FRANCO_WORDS)


def _correct_uncached(word: str, lexicon: dict[str, str]) -> str | None:
    limit = _max_distance(word)
    if not limit:
        return None
    matches = _ranked_matches(word, lexicon, limit)
    if not matches:
        return None
    # two different words equally close means the guess would be a coin toss
    if len(matches) > 1 and matches[0][0] == matches[1][0]:
        return None
    return matches[0][2]


def _correct(word: str, lexicon: dict[str, str]) -> str | None:
    """The Arabic for the one lexicon word word is a misspelling of, if any."""
    if lexicon is FRANCO_WORDS:
        return _default_correction(word)
    return _correct_uncached(word, lexicon)


def suggest_franco(word: str, n: int = 3,
                    lexicon: dict[str, str] | None = None,
                    max_distance: float | None = None) -> list[tuple[str, str]]:
    """Suggest the known franco words a misspelled word was probably meant as.

    This is the "did you mean" list. Suggestions are ranked by a spelling
    distance that knows franco: a swapped vowel, a dropped hamza or h written
    for 7 cost little, while an extra consonant costs a lot. Stretched letters
    are shrunk first, so "shokraaaaan" finds "shokran". Each Arabic word is
    suggested once, under its closest spelling.

    Args:
        word: one franco word.
        n: the most suggestions to return.
        lexicon: franco spelling to Arabic word. Defaults to the shipped one.
        max_distance: how far a suggestion may be. Defaults to a limit that
            grows with the word, a little looser than the one franco_to_arabic
            uses when it corrects on its own.

    Returns:
        (franco spelling, Arabic) pairs, closest first. Empty if nothing is
        close. A word that is already known comes back as its only suggestion.

    Raises:
        TypeError: if word is not a str.

    Example:
        >>> suggest_franco("shokrn")[0]
        ('shokran', 'شكرا')
    """
    if not isinstance(word, str):
        raise TypeError(f"word must be a str, got {type(word).__name__}")
    words = lexicon if lexicon is not None else FRANCO_WORDS
    word = word.lower().strip()
    if not word:
        return []
    if word in words:
        return [(word, words[word])]

    forms = _unstretch(word) or [word]
    limit = max_distance if max_distance is not None else max(
        _max_distance(forms[0]) + 0.2, 0.8)

    best: dict[str, tuple[float, str, str]] = {}
    for form in forms:
        for candidate in _ranked_matches(form, words, limit):
            arabic = candidate[2]
            if arabic not in best or candidate < best[arabic]:
                best[arabic] = candidate
    return [(key, arabic) for _, key, arabic in sorted(best.values())[:n]]


# --------------------------------------------------------------------------
# Franco to Arabic
# --------------------------------------------------------------------------

def _lookup(word: str, lexicon: dict[str, str]) -> str | None:
    """Exact lexicon hit, allowing the article glued to the front."""
    known = lexicon.get(word)
    if known is not None:
        return known

    # "elshoghl" is the definite article glued to a word the lexicon knows
    for prefix in ARTICLE_PREFIXES:
        if word.startswith(prefix) and len(word) > len(prefix):
            stem = lexicon.get(word[len(prefix):])
            if stem is not None:
                return ARTICLE + stem
    return None


def _lookup_corrected(word: str, lexicon: dict[str, str]) -> str | None:
    """Spelling-corrected hit, allowing the article glued to the front."""
    fixed = _correct(word, lexicon)
    if fixed is not None:
        return fixed
    for prefix in ARTICLE_PREFIXES:
        if word.startswith(prefix) and len(word) > len(prefix):
            stem = _correct(word[len(prefix):], lexicon)
            if stem is not None:
                return ARTICLE + stem
    return None


def _franco_word_to_arabic(word: str, lexicon: dict[str, str],
                        table: dict[str, str], vowels: str,
                        correct: bool) -> str:
    """Convert one franco word, trying each layer in turn."""
    word = word.lower()

    if _LAUGHTER.fullmatch(word):
        return LAUGH

    forms = _unstretch(word) or [word]

    for form in forms:
        known = _lookup(form, lexicon)
        if known is not None:
            return known

    if correct:
        for form in forms:
            guess = _lookup_corrected(form, lexicon)
            if guess is not None:
                return guess

    return _map_longest_first(forms[0], table, _LONGEST_FRANCO_KEY,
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
                    vowels: str = "short", correct: bool = True) -> str:
    """Convert franco Arabic into Arabic script.

    Each word is looked up in the lexicon first, then with stretched letters
    shrunk ("hamoooot"), then spelling-corrected against the lexicon. Words
    none of these find are transliterated character by character, which is a
    guess.

    This step must run before remove_digits or remove_punctuation, because in
    franco the digits are letters.

    Args:
        text: franco text, e.g. "ezzayak ya 3am".
        lexicon: franco spelling to Arabic word. Defaults to the shipped one.
        table: franco character to Arabic character. Defaults to the shipped one.
        vowels: "short" leaves an interior single vowel unwritten, which
            matches Arabic orthography. "long" writes every vowel.
        correct: replace a misspelled word with the lexicon word it is
            closest to, when exactly one is close enough. Turn it off to
            transliterate every unknown word as written.

    Returns:
        The Arabic text, words joined by single spaces.

    Raises:
        TypeError: if text is not a str.
        ValueError: if vowels is not "short" or "long".

    Example:
        >>> franco_to_arabic("ezzayak ya 3am")
        'إزيك يا عم'
        >>> franco_to_arabic("hamoooooot")
        'هموت'
    """
    if vowels not in ("short", "long"):
        raise ValueError(f"vowels must be 'short' or 'long', got {vowels!r}")

    words = lexicon if lexicon is not None else FRANCO_WORDS
    chars = table if table is not None else FRANCO_TO_AR

    converted = [_franco_word_to_arabic(word, words, chars, vowels, correct)
                for word in word_tokenize(text)]
    return normalize_whitespace(" ".join(_join_articles(converted)))


# --------------------------------------------------------------------------
# Arabic to franco
# --------------------------------------------------------------------------

def _arabic_index(lexicon: dict[str, str]) -> tuple[dict, dict]:
    """Index an Arabic to franco word list two ways.

    The exact index only drops tashkeel. The loose one also folds the letter
    forms people mix up (أ إ آ to ا, ة to ه, ى to ي), so "قهوه" still finds
    "قهوة". The exact index is tried first, which is what keeps "على" and
    "علي" apart when they are written correctly.
    """
    exact, loose = {}, {}
    for arabic, franco in lexicon.items():
        exact.setdefault(_TASHKEEL.sub("", arabic), franco)
        loose.setdefault(normalize_arabic(arabic), franco)
    return exact, loose


_DEFAULT_ARABIC_INDEX = _arabic_index(ARABIC_WORDS)


# one letter prefixes Arabic writes joined to the next word: and, with
_ARABIC_PREFIXES = (("و", "w"), ("ب", "b"))


def _arabic_lookup(word: str, index: tuple[dict, dict]) -> str | None:
    """Find word in the index, allowing a leading و, ب and ال."""
    exact, loose = index
    known = exact.get(word) or loose.get(normalize_arabic(word))
    if known is not None:
        return known
    for prefix, franco in _ARABIC_PREFIXES:
        if word.startswith(prefix) and len(word) > 3:
            rest = _arabic_lookup(word[1:], index)
            if rest is not None:
                return franco + rest
    if word.startswith(ARTICLE) and len(word) > 3:
        rest = _arabic_lookup(word[2:], index)
        if rest is not None:
            return "el" + rest
    return None


def _arabic_word_to_franco(word: str, index: tuple[dict, dict],
                            table: dict[str, str]) -> str:
    """Convert one Arabic word, word list first and character map second."""
    clean = _TASHKEEL.sub("", word)
    # Arabic has no letters to tell vowel from consonant here, so every
    # stretched run is shrunk to one letter first, then to two
    forms = _unstretch(clean, vowels=frozenset()) or [clean]
    for form in forms:
        known = _arabic_lookup(form, index)
        if known is not None:
            return known
    return _map_longest_first(forms[0], table, _LONGEST_AR_KEY)


@register_step("arabic_to_franco")
@require_str
def arabic_to_franco(text: str, table: dict[str, str] | None = None,
                    lexicon: dict[str, str] | None = None) -> str:
    """Convert Arabic script into franco.

    A known word is written the way people spell it in franco, taken from a
    word list, so "ازيك" becomes "ezzayak". An unknown word falls back to a
    character map, which writes no short vowels ("azyk"). Tashkeel and
    stretched letters ("حلوووو") are removed first.

    Args:
        text: Arabic text.
        table: Arabic character to franco. Defaults to the shipped one.
        lexicon: Arabic word to franco spelling. Defaults to the shipped one.
            Pass {} to use the character map alone.

    Returns:
        The franco text, with spacing and any Latin characters left as they are.

    Raises:
        TypeError: if text is not a str.

    Example:
        >>> arabic_to_franco("ازيك يا عم")
        'ezzayak ya 3am'
        >>> arabic_to_franco("ازيك يا عم", lexicon={})
        'azyk ya 3m'
    """
    chars = table if table is not None else AR_TO_FRANCO
    index = (_DEFAULT_ARABIC_INDEX if lexicon is None
            else _arabic_index(lexicon))
    return _ARABIC_WORD.sub(
        lambda match: _arabic_word_to_franco(match.group(), index, chars),
        text)
