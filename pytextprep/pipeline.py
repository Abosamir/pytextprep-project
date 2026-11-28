"""The Pipeline engine.

Pipeline holds no cleaning logic. It resolves step names through the registry
when it is built, then calls them in order.
"""

from .registry import check_params, get_step, Step
from .steps import word_tokenize


class Pipeline:
    """Run a fixed list of cleaning steps over one text or many.

    Args:
        steps: pairs of ``(step_name, params)``, run in the order given.

    Raises:
        UnknownStepError: if a step name is not registered.
        InvalidStepParamsError: if a parameter is not in a step's signature.

    Example:
        >>> pipeline = Pipeline([("remove_urls", {}), ("lowercase", {})])
        >>> pipeline.transform("Visit https://iti.com NOW")
        'visit now'
    """

    def __init__(self, steps: list[tuple[str, dict]]) -> None:
        self._steps: list[tuple[str, dict, Step]] = []
        for name, params in steps:
            function = get_step(name)
            check_params(name, params)
            self._steps.append((name, dict(params), function))

    @property
    def steps(self) -> list[tuple[str, dict]]:
        """The configured steps, as ``(name, params)`` pairs."""
        return [(name, dict(params)) for name, params, _ in self._steps]

    def transform(self, text: str, return_tokens: bool = False) -> str | list[str]:
        """Run every step over one text.

        Args:
            text: the raw input text.
            return_tokens: return the result split into words instead of a string.

        Returns:
            The cleaned text, or its tokens when ``return_tokens`` is true.
        """
        for _, params, function in self._steps:
            text = function(text, **params)
        if return_tokens:
            return word_tokenize(text)
        return text

    def transform_batch(self, texts: list[str], return_tokens: bool = False) -> list:
        """Run every step over each text, keeping the input order."""
        return [self.transform(text, return_tokens) for text in texts]

    def __repr__(self) -> str:
        if not self._steps:
            return "Pipeline([])"
        lines = [f"    ({name!r}, {params!r})," for name, params, _ in self._steps]
        return "Pipeline([\n" + "\n".join(lines) + "\n])"