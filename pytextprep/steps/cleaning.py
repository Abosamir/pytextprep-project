import string
from functools import wraps
import re
from ..registry import register_step

_EMOJI_RANGES = (
    (0x1F300, 0x1FAFF),
    (0x2600, 0x27BF),
)
_EXCLUDED_CODEPOINTS = {
    0xFE0F,  # variation selector-16
    0x200D,  # zero-width joiner
    0x00A9,  # © copyright sign
    0x2122,  # ™ trade mark sign
    0x2605,  # ★ black star (inside U+2600..U+27BF)
}

SPACES_RE = re.compile(r"\s+")
URL_RE = re.compile(r"https?://\S*[^\s.,!?;:]|www\.\S*[^\s.,!?;:]")
MAIL_RE = re.compile(r"\S+@\S+[\s]?")


def require_str(func):

    @wraps(func)

    def wrapper(text, *args, **kwargs):
        if not isinstance(text, str):
            raise  TypeError(f"{func.__name__}() expects str, got {type(text).__name__}")

        return func(text, *args, **kwargs)

    return wrapper

@register_step("lowercase")
@require_str
def lowercase(text: str) -> str:
    """This function is to make all the text letters to be in lowercase.

    Args:
        text (str): the raw input text.

    Returns:
        str: the result text after lowering it.
    """
    return text.casefold()

@register_step("normalize_whitespace")
@require_str
def normalize_whitespace(text: str) -> str:
    """This function is made to remove multiple white spaces and taps and also newlines.

    Args:
        text (str): the raw input text.

    Returns:
        str: the result text after removing unnecessary spaces.
    """

    return SPACES_RE.sub(" ", text).strip()


@register_step("remove_urls")
@require_str
def remove_urls(text: str, replace_with: str = "") -> str:

    """This function is to remove urls from the raw text

    Args:
        text (str): the raw input text
        replace_with (_type_, optional): what you want to replace the urls with

    Returns:
        str: the result text after removing urls.
    """

    return normalize_whitespace(URL_RE.sub(replace_with, text))

@register_step("remove_emails")
@require_str
def remove_emails(text: str, replace_with: str = "") -> str:
    
    """This function is to remove emails from raw text

    Args:
        text (str): the raw input text
        replace_with (str, optional): what you want to replace the emails with

    Returns:
        str: the result text after removing emails.
    """

    return normalize_whitespace(MAIL_RE.sub(replace_with, text))

@require_str
def is_emoji(char: str) -> bool:
    """detect if a given character is an emoji.

    Args:
        char (str): the character we will put on test.

    Returns:
        bool: True is an emoji, and False if not.
    """
    if not char or len(char) != 1:
        return False

    code = ord(char)
    if code in _EXCLUDED_CODEPOINTS:
        return False

    return any(start <= code <= end for start, end in _EMOJI_RANGES)

@register_step("remove_punctuation")
@require_str
def remove_punctuation(text: str, keep_emojis: bool = True):
    """This function is made to remove punctuation from a string and also emojis if the user want

    Args:
        text (str): the raw input text
        keep_emojis (bool, optional): if you want to keep the emojis inside the raw text Defaults to True.

    Returns:
        str: the result text after removing punctuations and emojis (if needed). 
    """
    pun = set(string.punctuation)
    result_text = []

    for ch in text:

        # this got both ' and ’ 
        # think of it like ('’)
        if ch in "'\u2019":
            continue
        if not keep_emojis and is_emoji(ch):
            continue

        if ch in pun:
            result_text.append(" ")
        else:
            result_text.append(ch)

    return normalize_whitespace("".join(result_text))

@register_step("normalize_repeating_chars")
@require_str
def normalize_repeating_chars(text, keep=1):

    return re.sub(r'(.)\1{2,}', lambda m: m.group(1) * keep, text)

@register_step("remove_digits")
@require_str
def remove_digits(text: str) -> str:

    """_summary_

    Args:
        text (str): _description_

    Returns:
        str: _description_
    """
    result_text = ""
    for ch in text:
        if ch.isdigit():
            continue
        else:
            result_text += ch

    return normalize_whitespace(result_text)


if __name__ == "__main__":
    print(remove_digits("Roam 123"))
