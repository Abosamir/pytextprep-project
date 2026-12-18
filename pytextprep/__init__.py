"""PyTextPrep: pure Python text cleaning for NLP."""

__version__ = "0.1.0"

from .registry import register_step, get_step, available_steps
from .pipeline import Pipeline
from .exceptions import PyTextPrepError, UnknownStepError, InvalidStepParamsError
from .steps import (
    lowercase,
    normalize_whitespace,
    remove_urls,
    remove_emails,
    remove_punctuation,
    normalize_repeating_chars,
    is_emoji,
    word_tokenize,
    sent_tokenize,
    remove_stopwords,
    expand_contractions,
    stem,
    normalize_arabic,
    remove_digits,
    franco_to_arabic,
    arabic_to_franco,
    suggest_franco,
)