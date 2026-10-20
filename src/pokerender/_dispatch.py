"""Dispatch sprite functions by the runtime type of their first argument."""

from collections.abc import Callable
from functools import wraps
from inspect import signature
from typing import Any, Concatenate, cast, get_type_hints

from .assets import Sprite

_registries: dict[Callable[..., Any], dict[type, Callable[..., Any]]] = {}


def declare[S: Sprite, **P, R](
    func: Callable[Concatenate[S, P], R],
) -> Callable[Concatenate[S, P], R]:
    """Declare a dispatcher, preserving the fallback's public signature."""

    @wraps(func)
    def wrapper(s: S, /, *args: P.args, **kwargs: P.kwargs) -> R:
        registry = _registries[wrapper]
        for cls in type(s).__mro__:
            if cls in registry:
                handler = cast(Callable[Concatenate[S, P], R], registry[cls])
                return handler(s, *args, **kwargs)
        return func(s, *args, **kwargs)

    _registries[wrapper] = {}

    return wrapper


def register[S: Sprite, **P, R](
    dispatcher: Callable[..., R],
) -> Callable[[Callable[Concatenate[S, P], R]], Callable[Concatenate[S, P], R]]:
    """Register an implementation, dropping keywords absent from its signature."""
    while dispatcher not in _registries:
        wrapped = getattr(dispatcher, "__wrapped__", None)
        if wrapped is None:
            raise TypeError("dispatcher is not a declared dispatch function")
        dispatcher = cast(Callable[..., R], wrapped)

    def wrapper(f: Callable[Concatenate[S, P], R]) -> Callable[Concatenate[S, P], R]:
        parameters = signature(f).parameters

        def adapted(s: S, /, *args: P.args, **kwargs: P.kwargs) -> R:
            return cast(Callable[..., R], f)(
                s,
                *args,
                **{key: value for key, value in kwargs.items() if key in parameters},
            )

        cls = next(iter(get_type_hints(f).values()))
        registry = _registries[dispatcher]
        registry[cls] = adapted
        return f

    return wrapper
