"""Table of cleaning steps.

Every step function registers itself here with :func:`register_step`. Anything
that needs a step asks for it through :func:`get_step`, so nothing outside this
module touches the table.
"""

import difflib
import inspect
from typing import Callable

from .exceptions import InvalidStepParamsError, UnknownStepError

Step = Callable[..., str]

_REGISTRY: dict[str, Step] = {}


def register_step(name: str) -> Callable[[Step], Step]:
    """Register a step function under a public name.

    Args:
        name: the name users pass to a Pipeline, e.g. ``"remove_urls"``.

    Returns:
        A decorator that stores the function and returns it unchanged.

    Raises:
        ValueError: if the name is already taken.

    Example:
        A step is registered by decorating it::

            @register_step("shout")
            def shout(text: str) -> str:
                return text.upper()

        Registering a name twice is refused, so a typo cannot shadow a step.

        >>> register_step("remove_urls")(str.strip)
        Traceback (most recent call last):
            ...
        ValueError: step 'remove_urls' is already registered
    """
    def decorator(func: Step) -> Step:
        if name in _REGISTRY:
            raise ValueError(f"step '{name}' is already registered")
        _REGISTRY[name] = func
        return func
    return decorator


def available_steps() -> list[str]:
    """Return every registered step name, sorted.

    Example:
        >>> "remove_urls" in available_steps()
        True
    """
    return sorted(_REGISTRY)


def get_step(name: str) -> Step:
    """Look up a step function by name.

    Args:
        name: a registered step name.

    Returns:
        The step function.

    Raises:
        UnknownStepError: if no step has that name. The message suggests the
            closest registered name when there is one.

    Example:
        >>> get_step("lowercase")("ABC")
        'abc'
    """
    if name not in _REGISTRY:
        message = f"'{name}' is not a step."
        close = difflib.get_close_matches(name, _REGISTRY, n=1)
        if close:
            message += f" Did you mean '{close[0]}'?"
        raise UnknownStepError(message)
    return _REGISTRY[name]


def step_params(name: str) -> set[str]:
    """Return the keyword parameters a step accepts, excluding the text itself.

    Example:
        >>> sorted(step_params("remove_urls"))
        ['replace_with']
    """
    parameters = list(inspect.signature(get_step(name)).parameters)
    return set(parameters[1:])


def check_params(name: str, params: dict) -> None:
    """Check a step's configured parameters before the pipeline runs.

    Args:
        name: a registered step name.
        params: the keyword arguments the user configured.

    Raises:
        UnknownStepError: if the step name is not registered.
        InvalidStepParamsError: if a parameter name is not in the signature.

    Example:
        >>> check_params("remove_urls", {"replace_with": "<URL>"})
    """
    allowed = step_params(name)
    unknown = sorted(set(params) - allowed)
    if unknown:
        bad = unknown[0]
        message = f"{name}() got an unexpected parameter '{bad}'"
        close = difflib.get_close_matches(bad, allowed, n=1)
        if close:
            message += f". Did you mean '{close[0]}'?"
        raise InvalidStepParamsError(message)
