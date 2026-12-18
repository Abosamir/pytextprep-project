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
from pytextprep import franco_to_arabic, arabic_to_franco, suggest_franco

print(franco_to_arabic("ezzayak ya 3am"))        # إزيك يا عم
print(franco_to_arabic("hamooooooot"))           # هموت    (stretched letters)
print(franco_to_arabic("enta bthazeeeeeery"))    # انت بتهزري
print(franco_to_arabic("shokrn gedan"))          # شكرا جدا (spelling corrected)
print(suggest_franco("mabrok"))                  # [('mabrook', 'مبروك')]  did you mean

print(arabic_to_franco("ازيك يا عم"))            # ezzayak ya 3am
print(arabic_to_franco("ازيك يا عم", lexicon={})) # azyk ya 3m  (character map only)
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
│       ├── franco_words.tsv
│       └── arabic_words.tsv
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
| `franco_to_arabic` | `text`, `lexicon=None`, `table=None`, `vowels="short"`, `correct=True` | `"ezzayak ya 3am"` → `"إزيك يا عم"`, `"hamooooot"` → `"هموت"` | `test_franco` |
| `arabic_to_franco` | `text`, `table=None`, `lexicon=None` | `"ازيك يا عم"` → `"ezzayak ya 3am"` | `test_franco` |
| `suggest_franco` | `word`, `n=3`, `lexicon=None`, `max_distance=None` | `"shokrn"` → `[("shokran", "شكرا")]` | `test_franco` |
| `Pipeline` | `steps` | see Example 2 | `test_pipeline` |
| `Pipeline.transform` | `text`, `return_tokens=False` | see Example 2 | `test_pipeline` |
| `Pipeline.transform_batch` | `texts`, `return_tokens=False` | `["A", "", "B"]` → `["a", "", "b"]` | `test_pipeline` |
| `register_step`, `get_step`, `available_steps` | `name` | see "Adding your own step" | `test_pipeline` |

`word_tokenize`, `sent_tokenize`, `suggest_franco` and `is_emoji` return lists or booleans, so they are plain functions and not pipeline steps. Use `transform(text, return_tokens=True)` to get tokens from a pipeline.

## License

MIT. See `LICENSE`.
