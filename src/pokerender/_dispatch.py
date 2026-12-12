"""Dispatch sprite functions by the runtime type of their first argument."""

from collections.abc import Callable
from functools import wraps
from inspect import signature
from typing import Any, Concatenate, cast, get_type_hints

from .assets import Sprite

_registries: dict[Callable[..., Any], dict[type, Callable[..., Any]]] = {}


def _declared(dispatcher: Callable[..., Any]) -> Callable[..., Any]:
    """Return the declared dispatcher wrapped by the given function."""
    while dispatcher not in _registries:
        wrapped = getattr(dispatcher, "__wrapped__", None)
        if wrapped is None:
            raise TypeError("dispatcher is not a declared dispatch function")
        dispatcher = cast(Callable[..., Any], wrapped)
    return dispatcher


def declare[S: Sprite, **P, R](
    func: Callable[Concatenate[S, P], R],
) -> Callable[Concatenate[S, P], R]:
    """Declare a dispatcher, preserving the fallback's public signature."""
    public = signature(func)

    @wraps(func)
    def wrapper(s: S, /, *args: P.args, **kwargs: P.kwargs) -> R:
        bound = public.bind(s, *args, **kwargs)
        bound.apply_defaults()
        registry = _registries[wrapper]
        for cls in type(s).__mro__:
            if cls in registry:
                return cast(Callable[..., R], registry[cls])(**bound.arguments)
        return cast(Callable[..., R], func)(**bound.arguments)

    _registries[wrapper] = {}
    return wrapper


def register[S: Sprite, **P, R](
    dispatcher: Callable[..., R],
) -> Callable[[Callable[Concatenate[S, P], R]], Callable[Concatenate[S, P], R]]:
    """Register an implementation, forwarding only the options it accepts."""
    declared = _declared(dispatcher)
    public = signature(declared)

    def wrapper(f: Callable[Concatenate[S, P], R]) -> Callable[Concatenate[S, P], R]:
        handler = signature(f)
        undeclared = set(handler.parameters) - set(public.parameters)
        if undeclared:
            names = ", ".join(sorted(undeclared))
            name = getattr(f, "__qualname__", "implementation")
            raise TypeError(f"{name}() accepts undeclared options: {names}")
        accepted = frozenset(handler.parameters)

        def adapted(**arguments: object) -> R:
            return cast(Callable[..., R], f)(
                **{key: value for key, value in arguments.items() if key in accepted}
            )

        cls = next(iter(get_type_hints(f).values()))
        _registries[declared][cls] = adapted
        return f

    return wrapper
