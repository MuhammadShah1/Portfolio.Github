"""Generic name -> class registry used to build pipeline components from config.

This is the mechanism that makes the pipeline "config-driven": a YAML file
can say ``type: csv`` and the registry resolves that string to the
``CsvExtractor`` class without the config module needing to import every
concrete implementation.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Generic, TypeVar

from etl_pipeline.exceptions import ComponentNotFoundError

T = TypeVar("T")


class Registry(Generic[T]):
    """A simple string-keyed registry with a ``@register`` decorator."""

    def __init__(self, kind: str) -> None:
        self._kind = kind
        self._components: dict[str, type[T]] = {}

    def register(self, name: str) -> Callable[[type[T]], type[T]]:
        def decorator(cls: type[T]) -> type[T]:
            if name in self._components:
                raise ValueError(f"{self._kind} '{name}' is already registered")
            self._components[name] = cls
            return cls

        return decorator

    def get(self, name: str) -> type[T]:
        try:
            return self._components[name]
        except KeyError as exc:
            available = ", ".join(sorted(self._components)) or "<none>"
            raise ComponentNotFoundError(
                f"Unknown {self._kind} type '{name}'. Available: {available}"
            ) from exc

    def create(self, component_type: str, **kwargs: object) -> T:
        return self.get(component_type)(**kwargs)

    def names(self) -> list[str]:
        return sorted(self._components)
