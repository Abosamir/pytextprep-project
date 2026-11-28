# PyTextPrep

PyTextPrep is a small, pure Python library that cleans raw text for Natural Language Processing.

It works in two ways:

* Call one cleaning function at a time.
* Describe a whole cleaning recipe once as a `Pipeline` and run it on any number of texts.

```
In : "I don't like spam emails! Visit https://test.com right NOW."
Out: "not like spam emails visit right"
```

The library uses only Python 3.10+ and its standard library. It has **zero runtime dependencies**.

## Installation

Install from TestPyPI:

```bash
pip install -i https://test.pypi.org/simple/ pytextprep-mohamedsamir
```

The package is installed as `pytextprep-mohamedsamir` but imported as `pytextprep`:

```python
import pytextprep
```

Or, for development, clone the repository and install it in editable mode:

```bash
git clone https://github.com/Abosamir/pytextprep-project
cd pytextprep-project
pip install -e .
```

Or skip installing and run Python from the project root, so `import pytextprep` finds the package folder.

## Running the tests

```bash
python -m unittest discover -s tests -v
```

The suite uses only `unittest`. There is one test module per `steps/` module, plus `test_pipeline.py`.

## Quick start

### Example 1: functional API

Every registered step is also a plain function you can import and call directly.

```python
from pytextprep import remove_urls, remove_punctuation, normalize_repeating_chars

raw_input = "   Check out https://example.com!! I looove NLP #2026 😊...   "

step1 = remove_urls(raw_input)            # "Check out !! I looove NLP #2026 😊..."
step2 = remove_punctuation(step1)         # "Check out I looove NLP 2026 😊"
step3 = normalize_repeating_chars(step2)

print(step3)
# Check out I love NLP 2026 😊
```

### Example 2: pipeline

```python
from pytextprep import Pipeline

nlp_pipeline = Pipeline([
    ("remove_urls", {}),
    ("expand_contractions", {}),
    ("remove_punctuation", {"keep_emojis": False}),
    ("remove_stopwords", {"custom_words": ["check"]}),
    ("lowercase", {}),
])

raw_text = "I don't like spam emails! Visit https://test.com right NOW."
print(nlp_pipeline.transform(raw_text))
# not like spam emails visit right
```

What each step does to the text:

| After step | Text |
| --- | --- |
| `remove_urls` | `I don't like spam emails! Visit right NOW.` |
| `expand_contractions` | `I do not like spam emails! Visit right NOW.` |
| `remove_punctuation` | `I do not like spam emails Visit right NOW` |
| `remove_stopwords` | `not like spam emails Visit right` |
| `lowercase` | `not like spam emails visit right` |

`lemmatize` was not chosen as a group 3 feature, so it is left out of this pipeline.

### Example 3: Arabic text

```python
from pytextprep import Pipeline

arabic = Pipeline([("normalize_arabic", {}), ("remove_punctuation", {})])
print(arabic.transform("أَهْلاً بِكُم في الـــمـعهد!!"))
# اهلا بكم في المعهد
```

### Example 4: Franco Arabic

```python
from pytextprep import franco_to_arabic, arabic_to_franco

print(franco_to_arabic("ezzayak ya 3am"))   # إزيك يا عم
print(arabic_to_franco("ازيك يا عم"))       # azyk ya 3m
```

### Pipeline features

```python
p = Pipeline([("lowercase", {}), ("remove_urls", {"replace_with": "<URL>"})])

p.transform("Visit https://iti.com NOW")                    # 'visit <URL> now'
p.transform("Hello World", return_tokens=True)             # ['hello', 'world']
p.transform_batch(["A", "", "B"])                          # ['a', '', 'b']
p.steps                                                    # [('lowercase', {}), ('remove_urls', {'replace_with': '<URL>'})]
print(p)
# Pipeline([
#     ('lowercase', {}),
#     ('remove_urls', {'replace_with': '<URL>'}),
# ])
```

### Errors you will see

Mistakes are caught when the pipeline is **built**, not when it runs.

```python
Pipeline([("remove_url", {})])
# UnknownStepError: 'remove_url' is not a step. Did you mean 'remove_urls'?

Pipeline([("remove_punctuation", {"keep_emoji": False})])
# InvalidStepParamsError: remove_punctuation() got an unexpected parameter 'keep_emoji'. Did you mean 'keep_emojis'?

lowercase(42)
# TypeError: expected str, got int
```

## How it is built

```
pytextprep-project/
├── pytextprep/
│   ├── __init__.py          # public API: Pipeline, the step functions, __version__
│   ├── registry.py          # register_step, get_step, available_steps, parameter checks
│   ├── pipeline.py          # Pipeline (no cleaning logic)
│   ├── exceptions.py        # PyTextPrepError, UnknownStepError, InvalidStepParamsError
│   ├── steps/
│   │   ├── cleaning.py      # group 1 functions and the str check decorator
│   │   ├── tokenizer.py     # word_tokenize, sent_tokenize
│   │   ├── filtering.py     # stopwords, contractions
│   │   ├── stemming.py      # Porter stemmer
│   │   ├── arabic.py        # normalize_arabic
│   │   └── franco.py        # franco_to_arabic, arabic_to_franco
│   └── resources/           # data files, loaded with importlib.resources
│       ├── stopwords_en.txt
│       ├── contractions_en.tsv
│       ├── franco_to_ar.tsv
│       ├── ar_to_franco.tsv
│       └── franco_words.tsv
├── tests/
├── README.md
└── LICENSE
```

* Each step is one function in `steps/`. It takes a `str` and returns a `str`.
* Each step registers itself once with `@register_step("name")`.
* `Pipeline` only looks steps up in the registry and calls them. It holds no cleaning logic.
* Unknown names are caught with `difflib.get_close_matches`. Bad parameters are caught with `inspect.signature`.

### Adding your own step

Write one decorated function. Nothing else needs editing.

```python
from pytextprep import register_step, Pipeline

@register_step("shout")
def shout(text: str) -> str:
    return text.upper()

Pipeline([("shout", {})]).transform("hi")   # 'HI'
```

Registering a name that already exists raises `ValueError`, so a new step cannot silently replace an old one.

## API reference

All functions take a `str` as the first argument. Any other type raises `TypeError`. An empty string returns `""` (or `[]` for tokenizers).

| Function | Parameters | Example | Test module |
| --- | --- | --- | --- |
| `lowercase` | `text` | `"NLP Rocks"` → `"nlp rocks"` | `test_cleaning` |
| `normalize_whitespace` | `text` | `"  a\t\tb\n c "` → `"a b c"` | `test_cleaning` |
| `remove_urls` | `text`, `replace_with=""` | `"see www.iti.gov.eg/courses, now"` → `"see , now"` | `test_cleaning` |
| `remove_emails` | `text`, `replace_with=""` | `"write to ali@iti.gov.eg today"` → `"write to today"` | `test_cleaning` |
| `remove_punctuation` | `text`, `keep_emojis=True` | `"stop-words, don't!! 😊"` → `"stop words dont 😊"` | `test_cleaning` |
| `normalize_repeating_chars` | `text`, `keep=1` | `"I looove it, sooo good"` → `"I love it, so good"` | `test_cleaning` |
| `remove_digits` | `text` | `"Room 101B"` → `"Room B"` | `test_cleaning` |
| `is_emoji` | `char` | `is_emoji("😀")` → `True` | `test_cleaning` |
| `word_tokenize` | `text` | `"State-of-the-art NLP, isn't it?"` → `["State-of-the-art", "NLP", "isn't", "it"]` | `test_tokenizer` |
| `sent_tokenize` | `text` | `"Dr. Ali paid 3.5 EGP. It was cheap!"` → `["Dr. Ali paid 3.5 EGP.", "It was cheap!"]` | `test_tokenizer` |
| `remove_stopwords` | `text`, `custom_words=None`, `extra_only=False` | `"This is not a good movie"` → `"not good movie"` | `test_filtering` |
| `expand_contractions` | `text` | `"Don't worry, I'm here"` → `"Do not worry, I am here"` | `test_filtering` |
| `stem` | `text` | `"ponies relational"` → `"poni relat"` | `test_stemming` |
| `normalize_arabic` | `text`, `taa_marbuta=True` | `"مُحَمَّدٌ"` → `"محمد"` | `test_arabic` |
| `franco_to_arabic` | `text`, `lexicon=None`, `table=None`, `vowels="short"` | `"ezzayak ya 3am"` → `"إزيك يا عم"` | `test_franco` |
| `arabic_to_franco` | `text`, `table=None` | `"ازيك يا عم"` → `"azyk ya 3m"` | `test_franco` |
| `Pipeline` | `steps` | see Example 2 | `test_pipeline` |
| `Pipeline.transform` | `text`, `return_tokens=False` | see Example 2 | `test_pipeline` |
| `Pipeline.transform_batch` | `texts`, `return_tokens=False` | `["A", "", "B"]` → `["a", "", "b"]` | `test_pipeline` |
| `register_step`, `get_step`, `available_steps` | `name` | see "Adding your own step" | `test_pipeline` |

`word_tokenize`, `sent_tokenize` and `is_emoji` return lists or booleans, so they are plain functions and not pipeline steps. Use `transform(text, return_tokens=True)` to get tokens from a pipeline.

## Group 3 features chosen, and why

* **Porter stemmer (`stem`)**: the original 1980 algorithm, steps 1a to 5b, written from Martin Porter's description. It is the largest feature in the brief and the classic way to collapse word forms (`running` → `run`, `connected` → `connect`).
* **Arabic normalization (`normalize_arabic`)**: removes tashkeel and tatweel, unifies alef forms (`أ إ آ` → `ا`), maps `ى` → `ي`, and optionally `ة` → `ه`. Arabic is the main language of the target users, and the same word is written many ways.
* **Franco Arabic transliteration (`franco_to_arabic`, `arabic_to_franco`)**: an extra feature of my own. Franco (Arabizi) is Arabic written in Latin letters and digits (`3` = ع, `7` = ح, `5` = خ). It is how most Egyptians type on phones, so any social media dataset meets it. Franco to Arabic first looks words up in a shipped lexicon, then falls back to letter by letter transliteration. It is tested against a gold file in `tests/data/franco_gold.tsv`.

Optional group 1 extras: `remove_digits` and the `is_emoji` helper.

## Known limitations

* **English first tokenizer.** `word_tokenize` only matches ASCII letters and digits. Accented letters are dropped (`café` → `caf`), and Arabic words are dropped entirely. Steps that tokenize internally (`remove_stopwords`, `stem`) therefore remove Arabic text. Use `normalize_arabic` and `remove_punctuation` for Arabic, not the token based steps.
* **ASCII punctuation only.** `remove_punctuation` removes the characters in `string.punctuation`. Unicode marks such as `—`, `«»`, `€` and Arabic `؟ ، ؛` are kept.
* **Repeated characters.** `normalize_repeating_chars` shortens any character repeated 3+ times, not only letters, so `"1000"` becomes `"10"`.
* **Contractions next to punctuation.** `expand_contractions` splits on spaces, so `"I'm,"` (comma attached) is not expanded. Run it before `remove_punctuation` and expect misses on tokens with punctuation stuck to them.
* **Emails.** `remove_emails` also removes punctuation directly after the address (`"a@b.com, ok"` → `"ok"`).
* **Stopwords.** `custom_words` is compared in lowercase against the text, so pass custom words in lowercase.
* **`normalize_arabic`** maps `ة` → `ه` by default. Pass `taa_marbuta=False` to keep `ة`.
* **Franco to Arabic is a best guess** for words not in the lexicon, because Franco writes short vowels that Arabic does not, and regional conventions differ.
* **Sentence splitting** is rule based. It does not split after `Dr.`, `Mr.`, `Mrs.`, `Ms.`, `e.g.`, `i.e.`, `etc.` or inside numbers like `3.14`, but other abbreviations will cause a split.

## License

MIT. See `LICENSE`.
